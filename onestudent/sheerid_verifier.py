"""
SheerID Gemini Student Verifier - API-Based Implementation

Features:
- Direct SheerID REST API calls (no browser)
- Multi-document upload (tuition receipt, transcript, ID card)
- Consistent student info via StudentInfo class
- University-specific styling
"""

import re
import os
import logging
import asyncio
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import httpx

from . import config
from .name_generator import generate_name, generate_birth_date
from .student_info import StudentInfo, create_student_info
from .img_generator import generate_all_documents
from .stats import stats, select_university_weighted
from .anti_detect import get_headers, get_fingerprint, random_delay

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='[%(asctime)s] [%(levelname)s] %(message)s',
    datefmt='%H:%M:%S',
)
logger = logging.getLogger(__name__)

# SheerID API base URL
SHEERID_API_URL = "https://services.sheerid.com/rest/v2"


class GeminiStudentVerifier:
    """Gemini Student Verification via SheerID API (Async)"""
    
    def __init__(self, verification_id: str):
        """
        Initialize verifier
        
        Args:
            verification_id: SheerID verification ID from URL
        """
        self.verification_id = verification_id
        self.organization = None
        self.fingerprint = get_fingerprint()
    
    @staticmethod
    def parse_verification_id(url: str) -> Optional[str]:
        """Extract verification ID from SheerID URL"""
        match = re.search(r"verificationId=([a-f0-9]{24})", url, re.IGNORECASE)
        if not match and "/verification/" in url:
            match = re.search(r"/verification/([a-f0-9]{24})", url, re.IGNORECASE)
        return match.group(1) if match else None
    
    async def _request(
        self, 
        client: httpx.AsyncClient, 
        method: str, 
        endpoint: str, 
        body: Dict = None
    ) -> Tuple[Dict, int]:
        """Make API request with anti-detection headers"""
        await random_delay()
        try:
            headers = get_headers()
            url = f"{SHEERID_API_URL}{endpoint}"
            
            if method == "GET":
                resp = await client.get(url, headers=headers)
            elif method == "POST":
                resp = await client.post(url, json=body, headers=headers)
            elif method == "DELETE":
                resp = await client.delete(url, headers=headers)
            elif method == "PUT":
                resp = await client.put(url, content=body, headers=headers)
            else:
                raise ValueError(f"Unsupported method: {method}")
            
            try:
                data = resp.json() if resp.text else {}
            except Exception:
                data = {"_text": resp.text}

            # Log rejected requests with response body: SheerID returns the
            # reason (errorIds) in a 400 body, which is the key debugging info.
            if resp.status_code >= 400:
                try:
                    body_text = resp.text[:800]
                except Exception:
                    body_text = "<unreadable>"
                logger.error(
                    "SheerID %s %s -> HTTP %s: %s",
                    method, endpoint, resp.status_code, body_text,
                )

            return data, resp.status_code
            
        except Exception as e:
            logger.error(f"Request failed: {e}")
            raise
    
    async def _upload_s3(
        self, 
        client: httpx.AsyncClient, 
        upload_url: str, 
        data: bytes, 
        content_type: str
    ) -> bool:
        """Upload document to S3 presigned URL"""
        try:
            resp = await client.put(
                upload_url, 
                content=data, 
                headers={"Content-Type": content_type},
                timeout=60.0
            )
            return 200 <= resp.status_code < 300
        except Exception as e:
            logger.error(f"S3 upload failed: {e}")
            return False

    
    def _save_documents(self, documents: List[Tuple[bytes, str, str]]) -> Optional[str]:
        """Save generated documents to data/docs/<verification_id>/ for admin review.

        Files are kept locally only for inspection; they are already uploaded to
        SheerID's S3 bucket by the caller. Returns the relative directory path,
        or None if saving failed.
        """
        try:
            doc_dir = (
                Path(__file__).resolve().parent.parent
                / "data" / "docs" / self.verification_id
            )
            doc_dir.mkdir(parents=True, exist_ok=True)
            for doc_bytes, filename, _mime_type in documents:
                (doc_dir / filename).write_bytes(doc_bytes)
            rel_dir = f"data/docs/{self.verification_id}"
            logger.info(f"Saved {len(documents)} documents locally: {rel_dir}")
            return rel_dir
        except Exception as e:
            logger.warning(f"Failed to save documents locally: {e}")
            return None

    def _generate_and_save(
        self, student_info
    ) -> Tuple[List[Tuple[bytes, str, str]], Optional[str]]:
        """先生成并落盘材料，供后台查看。

        无论后续校验/上传是否成功，只要材料生成成功就保留副本。
        返回 (documents, doc_dir)，生成失败时返回 ([], None)。
        """
        try:
            documents = generate_all_documents(student_info)
        except Exception as e:
            logger.error(f"生成材料失败: {e}")
            return [], None
        doc_dir = self._save_documents(documents)
        logger.info(
            f"材料已生成 {len(documents)} 个文件，本地副本: {doc_dir or '<保存失败>'}"
        )
        return documents, doc_dir

    async def check_link(self, client: httpx.AsyncClient) -> Dict:
        """Check if verification link is valid"""
        data, status = await self._request(client, "GET", f"/verification/{self.verification_id}")
        
        if status != 200:
            reason = ""
            if isinstance(data, dict):
                ids = data.get("errorIds") or []
                if ids:
                    reason = ", ".join(str(i) for i in ids)
                else:
                    reason = str(data.get("_text") or data.get("message") or "")[:200]
            return {"valid": False, "error": f"HTTP {status}" + (f": {reason}" if reason else "")}
        
        step = data.get("currentStep", "")
        # emailLoop 是「学生信息已提交、等邮箱确认」的正常可恢复中间态，不是错误。
        # 旧版本漏掉它导致进入该状态的单在 Step 1 就被判 Invalid step 并直接失败退款，
        # 走不到下面 Step 2.5 的读确认邮件流程。这里放行，由 Step 2.5 处理确认。
        valid_steps = ["collectStudentPersonalInfo", "docUpload", "sso", "emailLoop"]
        
        if step in valid_steps:
            return {"valid": True, "step": step}
        elif step == "success":
            return {"valid": False, "error": "Already verified"}
        elif step == "pending":
            return {"valid": False, "error": "Already pending review"}
        elif step == "error":
            error_ids = data.get("errorIds", [])
            return {"valid": False, "error": f"Error: {', '.join(error_ids)}"}
        
        return {"valid": False, "error": f"Invalid step: {step}"}
    
    async def _submit_student_info(self, client, first_name, last_name, birth_date, student_info):
        """REST 直连提交（备用路径：无浏览器时使用，通常会被 Turnstile 拦下）。"""
        body = {
            "firstName": first_name,
            "lastName": last_name,
            "birthDate": birth_date,
            "email": student_info.email,
            "phoneNumber": "",
            "organization": {
                "id": self.organization["id"],
                "idExtended": self.organization.get("idExtended", str(self.organization["id"])),
                "name": self.organization["name"],
            },
            "deviceFingerprintHash": self.fingerprint,
            "locale": "en-US",
            "metadata": {
                "marketConsentValue": False,
                "verificationId": self.verification_id,
            },
        }
        data, status = await self._request(
            client, "POST",
            f"/verification/{self.verification_id}/step/collectStudentPersonalInfo",
            body,
        )
        error_ids = []
        detail = ""
        if status != 200:
            if isinstance(data, dict):
                error_ids = [str(x) for x in (data.get("errorIds") or [])]
                detail = ", ".join(error_ids)
                if not detail:
                    detail = str(data.get("_text") or data.get("message") or "")[:300]
            logger.error(
                "Submit rejected (HTTP %s) for %s: %s",
                status, self.verification_id, detail or "<empty body>",
            )
            return False, data, status, error_ids, detail
        return True, data, status, error_ids, detail

    async def _submit_via_browser(self, first_name, last_name, birth_date, student_info,
                                  email_link_waiter=None):
        """用 Camoufox 真实填表 + 过 Turnstile 提交学生信息。"""
        from .browser_flow import submit_student_info
        headless = os.getenv("SHEERID_BROWSER_HEADLESS", "1").strip() != "0"

        # 填表前先把机构名换成 SheerID 的规范名 `Name (City, ST)`。
        # 配置里的 `Illinois Institute of Technology` 会同时前缀命中
        # `(Chicago, IL)` 和 `(Mumbai, MH)` 两个条目，而接口返回顺序里
        # Mumbai 在前 —— 结果「美国名校」被填成印度校区。用规范名可以钉死唯一一条。
        org_name = self.organization["name"]
        org_aliases = list(self.organization.get("aliases") or [])
        org_id = self.organization.get("id")
        try:
            from utils.sheerid_org import best_for_school, resolve

            hit = None
            if org_id:
                for cand in resolve(org_name, program_id=config.PROGRAM_ID):
                    if str(cand.get("id")) == str(org_id):
                        hit = (cand["id"], cand["name"])
                        break
            if hit is None:
                hit = best_for_school(os.getenv("SHEERID_SCHOOL", ""), program_id=config.PROGRAM_ID)
            if hit is None:
                from utils.sheerid_org import best as _best

                hit = _best(org_name, program_id=config.PROGRAM_ID)
            if hit:
                logger.info("机构规范名: %s -> id=%s %s", org_name, hit[0], hit[1])
                org_aliases = [org_name] + [a for a in org_aliases if a != org_name]
                org_name = hit[1]
        except Exception as exc:  # noqa: BLE001
            logger.warning("机构规范名解析失败（按原名继续）: %s: %s", type(exc).__name__, exc)

        try:
            return await submit_student_info(
                verification_id=self.verification_id,
                program_id=config.PROGRAM_ID,
                first_name=first_name,
                last_name=last_name,
                birth_date=birth_date,
                email=student_info.email,
                organization_name=org_name,
                organization_aliases=org_aliases,
                headless=headless,
                email_link_waiter=email_link_waiter,
            )
        except Exception as exc:  # noqa: BLE001
            logger.exception("browser submit error")
            return {
                "ok": False,
                "error": f"{type(exc).__name__}: {exc}",
                "status": None,
                "data": {},
                "diagnostics": {},
            }

    async def verify(
        self,
        first_name: str = None,
        last_name: str = None,
        birth_date: str = None,
    ) -> Dict:
        """
        Execute student verification flow using API calls
        
        Features:
        - Generates consistent student info via StudentInfo class
        - Uses university-specific styling
        - Uploads ALL documents (tuition receipt, transcript, ID card)
        
        Returns:
            Dict with success status, message, and details
        """
        
        # Generate student info（可用环境变量强制真实身份）
        env_first = os.getenv("SHEERID_FIRST_NAME", "").strip()
        env_last = os.getenv("SHEERID_LAST_NAME", "").strip()
        env_dob = os.getenv("SHEERID_BIRTH_DATE", "").strip()
        if env_first:
            first_name = env_first
        if env_last:
            last_name = env_last
        if env_dob:
            birth_date = env_dob

        if not first_name or not last_name:
            first_name, last_name = generate_name()
        if not birth_date:
            birth_date = generate_birth_date()
        
        # Select university with styling info
        # 地区由 SHEERID_REGION 决定（US / JP），学校池见 config.REGIONS。
        # 美国池里的 Toronto/UBC/Oxford/Cambridge 等非美国机构会被过滤掉。
        region = os.getenv("SHEERID_REGION", "US").strip().upper() or "US"
        pool = config.get_universities(region)
        logger.info("Region: %s (school pool: %d)", region, len(pool))
        env_school = os.getenv("SHEERID_SCHOOL", "").strip()
        if env_school:
            try:
                from .browser_flow import _school_match
                matched = next((u for u in pool
                                if _school_match(u.get("name", ""), env_school)), None)
            except Exception:
                matched = None
            self.organization = matched or {
                "id": 0,
                "name": env_school,
                "domain": "",
                "weight": 1,
                "idExtended": "0",
                "primary_color": (20, 40, 90),
                "secondary_color": (255, 255, 255),
                "id_format": "9_digits",
                "portal_name": "Student Portal",
            }
            logger.info("Using override school: %s", env_school)
        else:
            universities = pool
            if region in ("US", "USA") and os.getenv("SHEERID_US_ONLY", "1").strip() != "0":
                us_only = [u for u in universities
                           if str(u.get("domain", "")).lower().endswith((".edu", ".us"))]
                if us_only:
                    universities = us_only
            self.organization = select_university_weighted(universities)
        
        # Create StudentInfo for consistent data across all documents
        student_info = create_student_info(
            first_name=first_name,
            last_name=last_name,
            birth_date=birth_date,
            university_config=self.organization
        )
        
        # 允许用真实可收信邮箱覆盖（emailLoop 步骤需要能收到确认邮件）
        override_email = os.getenv("SHEERID_EMAIL", "").strip()
        if override_email:
            student_info.email = override_email
            logger.info(f"Using override email: {override_email}")

        logger.info(f"Student: {student_info.full_name}")
        logger.info(f"Student ID: {student_info.student_id}")
        logger.info(f"Email: {student_info.email}")
        logger.info(f"School: {student_info.school_name}")
        logger.info(f"DOB: {birth_date}")
        logger.info(f"Verification ID: {self.verification_id}")

        # 材料在 Step 4 生成；一旦生成成功就无条件落盘（失败也保留副本）
        documents: List[Tuple[bytes, str, str]] = []
        doc_dir: Optional[str] = None

        proxy = os.getenv("SHEERID_PROXY", "").strip() or None
        if proxy:
            logger.info(f"Using proxy: {proxy}")
        async with httpx.AsyncClient(timeout=30.0, proxy=proxy) as client:
            try:
                # Step 1: Check current status
                logger.info("Step 1/5: Checking verification status...")
                check_result = await self.check_link(client)
                
                if not check_result.get("valid"):
                    error_msg = check_result.get("error", "Unknown error")
                    logger.error(f"Link check failed: {error_msg}")
                    return {
                        "success": False,
                        "message": error_msg,
                        "verification_id": self.verification_id,
                    }
                
                current_step = check_result.get("step", "")
                logger.info(f"Current step: {current_step}")
                email_confirmed_in_session = False
                
                # Step 2: Submit student info (if needed)
                if current_step == "collectStudentPersonalInfo":
                    browser_ok = False
                    if os.getenv("SHEERID_BROWSER_SUBMIT", "1").strip() != "0":
                        logger.info("Step 2/5: Submitting student info via Camoufox (Turnstile)...")
                        wait_seconds = float(os.getenv("SHEERID_EMAIL_WAIT", "300"))

                        async def _wait_link():
                            from .mail_reader import wait_for_sheerid_link
                            return await wait_for_sheerid_link(
                                timeout=wait_seconds,
                                verification_id=self.verification_id,
                            )

                        b_result = await self._submit_via_browser(
                            first_name, last_name, birth_date, student_info,
                            email_link_waiter=(
                                None
                                if os.getenv("SHEERID_MANUAL_CONFIRM", "0").strip() == "1"
                                else _wait_link
                            ),
                        )
                        if not b_result.get("ok"):
                            logger.error("Browser submit failed: %s", b_result.get("error"))
                            stats.record(self.organization["name"], False)
                            b_data = b_result.get("data") or {}
                            return {
                                "success": False,
                                "message": b_result.get("error") or "浏览器提交失败",
                                "verification_id": self.verification_id,
                                "http_status": b_result.get("status"),
                                "error_ids": [str(x) for x in (b_data.get("errorIds") or [])],
                                "response": str(b_data)[:2000],
                                "diagnostics": b_result.get("diagnostics"),
                            }
                        data = b_result.get("data") or {}
                        current_step = data.get("currentStep", "") or current_step
                        browser_ok = True
                        logger.info(f"After browser submit, step: {current_step}")
                        if current_step == "emailLoop" and os.getenv("SHEERID_MANUAL_CONFIRM", "0").strip() == "1":
                            logger.info("Manual-confirm mode: generating documents now, waiting for user to open email link")
                            documents, doc_dir = self._generate_and_save(student_info)
                            return {
                                "success": False,
                                "manual_confirm_pending": True,
                                "message": "学生信息已提交，SheerID 确认邮件已发送，请手动打开邮箱里的确认链接",
                                "verification_id": self.verification_id,
                                "email": student_info.email,
                                "student": student_info.full_name,
                                "student_id": student_info.student_id,
                                "school": student_info.school_name,
                                "birth_date": birth_date,
                                "doc_count": len(documents),
                                "doc_dir": doc_dir,
                                "step": current_step,
                            }
                        diag = b_result.get("diagnostics") or {}
                        if diag.get("confirm_url"):
                            email_confirmed_in_session = True
                            logger.info("邮件链接已在同一浏览器会话中打开，重新检查步骤...")
                            await random_delay()
                            recheck = await self.check_link(client)
                            if not recheck.get("valid"):
                                stats.record(self.organization["name"], False)
                                return {
                                    "success": False,
                                    "message": f"邮箱确认后验证失败: {recheck.get('error')}",
                                    "verification_id": self.verification_id,
                                    "error_ids": [],
                                    "response": str(recheck)[:2000],
                                    "doc_dir": doc_dir,
                                }
                            current_step = recheck.get("step", current_step)
                            logger.info(f"After in-session email confirmation, step: {current_step}")
                    if not browser_ok:
                        ok, data, status, error_ids, detail = await self._submit_student_info(
                            client, first_name, last_name, birth_date, student_info
                        )
                        if not ok:
                            stats.record(self.organization["name"], False)
                            return {
                                "success": False,
                                "message": f"Submit failed: HTTP {status}"
                                           + (f" ({detail})" if detail else ""),
                                "verification_id": self.verification_id,
                                "http_status": status,
                                "error_ids": error_ids,
                                "response": str(data)[:2000],
                            }
                        if data.get("currentStep") == "error":
                            error_ids = [str(x) for x in (data.get("errorIds") or [])]
                            stats.record(self.organization["name"], False)
                            return {
                                "success": False,
                                "message": f"Error: {', '.join(error_ids)}",
                                "verification_id": self.verification_id,
                                "error_ids": error_ids,
                                "response": str(data)[:2000],
                            }
                        current_step = data.get("currentStep", "")
                        logger.info(f"After submit, step: {current_step}")
                else:
                    logger.info("Step 2/5: Skipping (already past info submission)")

                # Step 2.5: 邮箱确认（仅当浏览器内没有完成确认时）
                if current_step == "emailLoop" and not email_confirmed_in_session:
                    logger.info("Step 2.5/5: Waiting for SheerID confirmation email...")
                    from .mail_reader import wait_for_sheerid_link
                    wait_seconds = float(os.getenv("SHEERID_EMAIL_WAIT", "300"))
                    link = await wait_for_sheerid_link(timeout=wait_seconds, verification_id=self.verification_id)
                    if not link:
                        stats.record(self.organization["name"], False)
                        return {
                            "success": False,
                            "message": "学生信息已提交，但未收到 SheerID 确认邮件（检查 GMAIL_USER / GMAIL_APP_PASSWORD 与收件箱）",
                            "verification_id": self.verification_id,
                            "doc_dir": doc_dir,
                            "step": current_step,
                        }
                    try:
                        from .browser_flow import open_confirm_link
                        opened = await open_confirm_link(
                            link,
                            headless=os.getenv("SHEERID_BROWSER_HEADLESS", "1").strip() != "0",
                        )
                        logger.info("Email link opened in browser: ok=%s url=%s",
                                    opened.get("ok"), str(opened.get("final_url"))[:160])
                        if not opened.get("ok"):
                            logger.warning("Browser open failed, fallback to HTTP: %s",
                                           opened.get("error"))
                            resp = await client.get(link, follow_redirects=True)
                            logger.info("Email link opened via HTTP: %s", resp.status_code)
                    except Exception as exc:  # noqa: BLE001
                        logger.warning("Email link open failed: %s", exc)
                    await random_delay()
                    recheck = await self.check_link(client)
                    current_step = recheck.get("step", current_step)
                    logger.info(f"After email confirmation, step: {current_step}")
                    if current_step in ("error", ""):
                        return {
                            "success": False,
                            "message": f"邮箱确认后步骤异常: {current_step}",
                            "verification_id": self.verification_id,
                            "doc_dir": doc_dir,
                        }
                
                # Step 3: Skip SSO if needed
                if current_step == "sso":
                    logger.info("Step 3/5: Skipping SSO...")
                    await self._request(client, "DELETE", f"/verification/{self.verification_id}/step/sso")
                else:
                    logger.info("Step 3/5: No SSO step")
                
                # Step 4: Generate and save ALL documents
                logger.info("Step 4/5: Generating ALL documents with consistent info...")

                documents, doc_dir = self._generate_and_save(student_info)
                logger.info(f"Generated {len(documents)} documents:")
                for doc_bytes, filename, mime_type in documents:
                    logger.info(f"  - {filename}: {len(doc_bytes)/1024:.1f} KB ({mime_type})")

                if not documents:
                    stats.record(self.organization["name"], False)
                    return {
                        "success": False,
                        "message": "材料生成失败，未提交上传",
                        "verification_id": self.verification_id,
                        "doc_dir": doc_dir,
                    }
                
                # Request upload URLs for ALL documents
                files_list = [
                    {
                        "fileName": filename,
                        "mimeType": mime_type,
                        "fileSize": len(doc_bytes)
                    }
                    for doc_bytes, filename, mime_type in documents
                ]
                
                upload_body = {"files": files_list}
                
                logger.info(f"Requesting upload URLs for {len(files_list)} files...")
                data, status = await self._request(
                    client, "POST",
                    f"/verification/{self.verification_id}/step/docUpload",
                    upload_body
                )
                
                if not data.get("documents"):
                    stats.record(self.organization["name"], False)
                    return {
                        "success": False,
                        "message": "No upload URLs received",
                        "verification_id": self.verification_id,
                        "doc_dir": doc_dir,
                    }
                
                # Upload each document to its S3 URL
                upload_urls = data["documents"]
                logger.info(f"Received {len(upload_urls)} upload URLs")
                
                for i, (doc_bytes, filename, mime_type) in enumerate(documents):
                    if i >= len(upload_urls):
                        logger.warning(f"No upload URL for document {i+1}: {filename}")
                        continue
                    
                    upload_url = upload_urls[i].get("uploadUrl")
                    if not upload_url:
                        logger.warning(f"Invalid upload URL for: {filename}")
                        continue
                    
                    logger.info(f"Uploading {filename}...")
                    if not await self._upload_s3(client, upload_url, doc_bytes, mime_type):
                        logger.error(f"Failed to upload: {filename}")
                        # Continue with other uploads even if one fails
                    else:
                        logger.info(f"  ✓ Uploaded: {filename}")
                
                # Step 5: Complete upload
                logger.info("Step 5/5: Completing upload...")
                data, status = await self._request(
                    client, "POST",
                    f"/verification/{self.verification_id}/step/completeDocUpload"
                )
                
                final_step = data.get("currentStep", "pending")
                redirect_url = data.get("redirectUrl", "")
                
                logger.info(f"Final step: {final_step}")
                stats.record(self.organization["name"], True)
                
                return {
                    "success": True,
                    "pending": final_step in ["pending", "docReview"],
                    "message": "Verification submitted successfully",
                    "student": student_info.full_name,
                    "email": student_info.email,
                    "student_id": student_info.student_id,
                    "school": student_info.school_name,
                    "doc_count": len(documents),
                    "doc_dir": doc_dir,
                    "doc_types": ", ".join([f[1] for f in documents]),
                    "redirect_url": redirect_url,
                    "verification_id": self.verification_id,
                }
                
            except Exception as e:
                logger.error(f"Verification failed: {e}")
                if self.organization:
                    stats.record(self.organization["name"], False)
                return {
                    "success": False,
                    "message": str(e),
                    "verification_id": self.verification_id,
                    "doc_dir": doc_dir,
                }

    async def finish_after_manual_confirm(self) -> Dict:
        """用户手动点完邮件确认链接后调用：上传已落盘材料并完成验证。"""
        from pathlib import Path as _Path

        doc_dir = _Path(__file__).resolve().parent.parent / "data" / "docs" / self.verification_id
        mime_map = {
            ".png": "image/png",
            ".jpg": "image/jpeg",
            ".jpeg": "image/jpeg",
            ".pdf": "application/pdf",
        }
        documents = []
        if doc_dir.is_dir():
            for path in sorted(doc_dir.iterdir()):
                if path.is_file():
                    documents.append((
                        path.read_bytes(),
                        path.name,
                        mime_map.get(path.suffix.lower(), "application/octet-stream"),
                    ))
        if not documents:
            return {
                "success": False,
                "message": f"未找到已生成的材料目录: {doc_dir}",
                "verification_id": self.verification_id,
                "doc_dir": str(doc_dir),
            }

        proxy = os.getenv("SHEERID_PROXY", "").strip() or None
        async with httpx.AsyncClient(timeout=30.0, proxy=proxy) as client:
            check = await self.check_link(client)
            step = str(check.get("step", ""))
            logger.info("Resume after manual confirm: step=%s valid=%s", step, check.get("valid"))
            if not check.get("valid") or step in ("error", "emailLoop", "collectStudentPersonalInfo"):
                return {
                    "success": False,
                    "message": f"当前步骤: {step or check.get('error', 'unknown')}",
                    "verification_id": self.verification_id,
                    "doc_dir": str(doc_dir),
                    "step": step,
                    "error_ids": [str(x) for x in (check.get("errorIds") or [])],
                }

            files_list = [
                {"fileName": filename, "mimeType": mime_type, "fileSize": len(doc_bytes)}
                for doc_bytes, filename, mime_type in documents
            ]
            data, status = await self._request(
                client, "POST",
                f"/verification/{self.verification_id}/step/docUpload",
                {"files": files_list},
            )
            upload_urls = data.get("documents") or []
            if not upload_urls:
                return {
                    "success": False,
                    "message": f"No upload URLs received (HTTP {status})",
                    "verification_id": self.verification_id,
                    "doc_dir": str(doc_dir),
                    "response": str(data)[:2000],
                }

            for i, (doc_bytes, filename, mime_type) in enumerate(documents):
                if i >= len(upload_urls):
                    break
                upload_url = upload_urls[i].get("uploadUrl")
                if not upload_url:
                    continue
                ok = await self._upload_s3(client, upload_url, doc_bytes, mime_type)
                logger.info("Upload %s: %s", filename, ok)

            data, status = await self._request(
                client, "POST",
                f"/verification/{self.verification_id}/step/completeDocUpload",
            )
            final_step = data.get("currentStep", "pending")
            organization = getattr(self, "organization", None)
            if organization:
                stats.record(organization["name"], final_step != "error")
            logger.info("Final step after manual confirm: %s", final_step)
            return {
                "success": True,
                "pending": final_step in ("pending", "docReview"),
                "message": "Verification submitted successfully",
                "verification_id": self.verification_id,
                "doc_dir": str(doc_dir),
                "doc_count": len(documents),
                "final_step": final_step,
                "redirect_url": data.get("redirectUrl", ""),
            }
