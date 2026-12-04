"""SheerID 学生验证主程序"""
import os
import re
import random
import logging
import hashlib
import time
import httpx
from typing import Dict, Optional, Tuple

from . import config
from .name_generator import NameGenerator, generate_birth_date
from .img_generator import generate_image, generate_psu_email, DocumentType

# one/img_generator.py 已在导入时把仓库根目录塞进 sys.path，这里沿用同一顺序：
# 若被当作包导入（from one.sheerid_verifier import ...），先补一次根目录。
sys_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if sys_root not in __import__("sys").path:
    __import__("sys").path.insert(0, sys_root)
from utils.document_templates import generate_university_email

#: SheerID 申报的 organization 与文档机构必须一致。config.SCHOOLS 里 8 个条目
#: 全是 Penn State 校区（org id 沿用 IPEDS），所以全部映射到注册表里的 'psu'。
SCHOOL_UNIVERSITY = {sid: "psu" for sid in config.SCHOOLS}

#: 提交的文档类型。固定为“在读证明”：SheerID 的文档清单要求能看到 姓名+学校+
#: 当前学期注册状态，在读证明是三者同时具备的最小凭据；选课单次之，学费单最弱。
DOC_TYPE = DocumentType.ENROLLMENT_VERIFICATION

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='[%(asctime)s] [%(levelname)s] %(message)s',
    datefmt='%H:%M:%S'
)
logger = logging.getLogger(__name__)


def generate_realistic_fingerprint() -> str:
    """Generate realistic browser fingerprint to avoid fraud detection (Windows)"""
    # Realistic screen resolutions
    resolutions = ["1920x1080", "2560x1440"]
    # US timezones (offset from UTC)
    timezones = [-8, -7, -6, -5, -4]  # PST, MST, CST, EST, AST
    # User agent components
    chrome_versions = ["120", "121", "122", "123", "124", "125"]
    
    components = [
        str(int(time.time() * 1000)),  # Timestamp
        str(random.random()),           # Random seed
        random.choice(resolutions),     # Screen resolution
        str(random.choice(timezones)),  # Timezone offset
        "en-US",                         # Language
        "Win32",                         # Platform - Fixed to Windows to match UA
        str(random.randint(4, 16)),     # CPU cores
        random.choice(chrome_versions), # Browser version hint
    ]
    return hashlib.md5("|".join(components).encode()).hexdigest()


class SheerIDVerifier:
    """SheerID 学生身份验证器"""

    def __init__(self, verification_id: str):
        self.verification_id = verification_id
        self.device_fingerprint = generate_realistic_fingerprint()
        # Random Chrome version for realistic User-Agent
        chrome_ver = random.choice(["120.0.6099.109", "121.0.6167.85", "122.0.6261.94", "123.0.6312.58", "124.0.6367.78"])
        self.user_agent = f"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/{chrome_ver} Safari/537.36"
        self.http_client = httpx.Client(timeout=30.0)

    def __del__(self):
        if hasattr(self, "http_client"):
            self.http_client.close()

    @staticmethod
    def normalize_url(url: str) -> str:
        """规范化 URL（保留原样）"""
        return url

    @staticmethod
    def parse_verification_id(url: str) -> Optional[str]:
        """从 SheerID 链接里取 verificationId。

        原正则只认 24 位 hex，形态一变就失败。现在：优先取 verificationId 参数，
        其次退回到 /verify/<programId>/ 后面任何 16–64 位标识。
        """
        if not url:
            return None
        m = re.search(r"verificationId=([A-Za-z0-9_-]{8,64})", url, re.IGNORECASE)
        if m:
            return m.group(1)
        m = re.search(r"/verify/([A-Za-z0-9_-]{8,64})", url, re.IGNORECASE)
        if m:
            return m.group(1)
        bare = url.strip()
        if re.fullmatch(r"[A-Za-z0-9_-]{8,64}", bare):
            return bare
        return None

    def _sheerid_request(
        self, method: str, url: str, body: Optional[Dict] = None
    ) -> Tuple[Dict, int]:
        """发送 SheerID API 请求 - 使用浏览器风格的请求头"""
        headers = {
            "Content-Type": "application/json",
            "User-Agent": self.user_agent,
            "Accept": "application/json, text/plain, */*",
            "Accept-Language": "en-US,en;q=0.9",
            "Accept-Encoding": "gzip, deflate, br",
            "Origin": "https://services.sheerid.com",
            "Referer": f"https://services.sheerid.com/verify/{config.PROGRAM_ID}/",
        }

        try:
            last_exc = None
            for attempt in range(3):
                try:
                    response = self.http_client.request(
                        method=method, url=url, json=body, headers=headers
                    )
                    break
                except Exception as exc:  # noqa: BLE001
                    # 轮询期间的瞬时 SSL/连接抖动不该让整个流程崩掉
                    last_exc = exc
                    if attempt == 2:
                        raise
                    logger.warning(
                        f"SheerID 请求抖动，重试 {attempt + 1}/3: "
                        f"{type(exc).__name__}: {exc}"
                    )
                    time.sleep(2 * (attempt + 1))
            else:  # pragma: no cover
                raise last_exc  # type: ignore[misc]
            try:
                data = response.json()
            except Exception:
                data = response.text
            return data, response.status_code
        except Exception as e:
            logger.error(f"SheerID 请求失败: {e}")
            raise

    def _upload_to_s3(self, upload_url: str, img_data: bytes) -> bool:
        """上传 PNG 到 S3"""
        try:
            headers = {"Content-Type": "image/png"}
            response = self.http_client.put(
                upload_url, content=img_data, headers=headers, timeout=60.0
            )
            return 200 <= response.status_code < 300
        except Exception as e:
            logger.error(f"S3 上传失败: {e}")
            return False

    def verify(
        self,
        first_name: str = None,
        last_name: str = None,
        email: str = None,
        birth_date: str = None,
        school_id: str = None,
    ) -> Dict:
        """执行验证流程"""
        try:
            current_step = "initial"

            if not first_name or not last_name:
                name = NameGenerator.generate()
                first_name = name["first_name"]
                last_name = name["last_name"]

            school_id = school_id or config.DEFAULT_SCHOOL_ID
            school = config.SCHOOLS[school_id]
            uni_key = SCHOOL_UNIVERSITY.get(school_id, "psu")

            if not email:
                # 必须是申报机构的域名。旧实现是 generate_psu_email() →
                # 固定 'mit' → jsmith@mit.edu，既与 PSU 不符、又对同一姓名永远相同。
                email = generate_university_email(first_name, last_name, uni_key)
            if not birth_date:
                birth_date = generate_birth_date()

            logger.info(f"学生信息: {first_name} {last_name}")
            logger.info(f"邮箱: {email}")
            logger.info(f"学校: {school['name']}")
            logger.info(f"生日: {birth_date}")
            logger.info(f"验证 ID: {self.verification_id}")

            # 生成文档 PNG
            # 显式指定文档类型：随机类型 = 随机失败模式，且上传名必须与内容一致
            # （旧实现固定文件名 student_card.png，内容却是选课单/学费单/在读证明）。
            logger.info("步骤 1/4: 生成文档 PNG...")
            doc_type = DOC_TYPE
            img_data = generate_image(first_name, last_name, school_id, doc_type=doc_type,
                                      university_key=uni_key)
            file_size = len(img_data)
            upload_name = f"{doc_type.value}.png"
            logger.info(f"✅ PNG 大小: {file_size / 1024:.2f}KB  文件={upload_name}  文档机构={uni_key}")

            # 提交学生信息
            logger.info("步骤 2/4: 提交学生信息...")
            step2_body = {
                "firstName": first_name,
                "lastName": last_name,
                "birthDate": birth_date,
                "email": email,
                "phoneNumber": "",
                "country": "US",
                "organization": {
                    "id": int(school_id),
                    "idExtended": school["idExtended"],
                    "name": school["name"],
                },
                "deviceFingerprintHash": self.device_fingerprint,
                "locale": "en-US",
                "metadata": {
                    "marketConsentValue": False,
                    "refererUrl": f"{config.SHEERID_BASE_URL}/verify/{config.PROGRAM_ID}/?verificationId={self.verification_id}",
                    "verificationId": self.verification_id,
                    "flags": '{"collect-info-step-email-first":"default","doc-upload-considerations":"default","doc-upload-may24":"default","doc-upload-redesign-use-legacy-message-keys":false,"docUpload-assertion-checklist":"default","font-size":"default","include-cvec-field-france-student":"not-labeled-optional"}',
                    "submissionOptIn": "By submitting the personal information above, I acknowledge that my personal information is being collected under the privacy policy of the business from which I am seeking a discount",
                },
            }

            step2_data, step2_status = self._sheerid_request(
                "POST",
                f"{config.SHEERID_BASE_URL}/rest/v2/verification/{self.verification_id}/step/collectStudentPersonalInfo",
                step2_body,
            )

            if step2_status != 200:
                raise Exception(f"步骤 2 失败 (状态码 {step2_status}): {step2_data}")
            if step2_data.get("currentStep") == "error":
                error_msg = ", ".join(step2_data.get("errorIds", ["Unknown error"]))
                raise Exception(f"步骤 2 错误: {error_msg}")

            logger.info(f"✅ 步骤 2 完成: {step2_data.get('currentStep')}")
            current_step = step2_data.get("currentStep", current_step)

            # 跳过 SSO（如需要）
            if current_step in ["sso", "collectStudentPersonalInfo"]:
                logger.info("步骤 3/4: 跳过 SSO 验证...")
                step3_data, _ = self._sheerid_request(
                    "DELETE",
                    f"{config.SHEERID_BASE_URL}/rest/v2/verification/{self.verification_id}/step/sso",
                )
                logger.info(f"✅ 步骤 3 完成: {step3_data.get('currentStep')}")
                current_step = step3_data.get("currentStep", current_step)

            # 上传文档并完成提交
            logger.info("步骤 4/4: 请求并上传文档...")
            step4_body = {
                "files": [
                    {"fileName": upload_name, "mimeType": "image/png", "fileSize": file_size}
                ]
            }
            step4_data, step4_status = self._sheerid_request(
                "POST",
                f"{config.SHEERID_BASE_URL}/rest/v2/verification/{self.verification_id}/step/docUpload",
                step4_body,
            )
            if not step4_data.get("documents"):
                raise Exception("未能获取上传 URL")

            upload_url = step4_data["documents"][0]["uploadUrl"]
            logger.info("✅ 获取上传 URL 成功")
            if not self._upload_to_s3(upload_url, img_data):
                raise Exception("S3 上传失败")
            logger.info("✅ 学生证上传成功")

            step6_data, _ = self._sheerid_request(
                "POST",
                f"{config.SHEERID_BASE_URL}/rest/v2/verification/{self.verification_id}/step/completeDocUpload",
            )
            logger.info(f"✅ 文档提交完成: {step6_data.get('currentStep')}")
            final_status = step6_data

            # 不做状态轮询，直接返回等待审核
            return {
                "success": True,
                "pending": True,
                "message": "文档已提交，等待审核",
                "verification_id": self.verification_id,
                "redirect_url": final_status.get("redirectUrl"),
                "status": final_status,
            }

        except Exception as e:
            logger.error(f"❌ 验证失败: {e}")
            return {"success": False, "message": str(e), "verification_id": self.verification_id}


    def poll_status(self, attempts: int = 12, interval: float = 10.0) -> Dict:
        """轮询验证状态，直到终态或次数用尽。

        原实现提交完就返回「等待审核」，调用方永远不知道结果。补上
        GET /rest/v2/verification/{id}：把 currentStep / errorIds / rewardCode
        原样带回，用于区分 pending（转人工）与 error（被拒）。
        """
        url = f"{config.SHEERID_BASE_URL}/rest/v2/verification/{self.verification_id}"
        history = []
        terminal = {"success", "error", "reward", "complete"}
        step = None
        for i in range(max(1, attempts)):
            data, status = self._sheerid_request("GET", url)
            step = data.get("currentStep") if isinstance(data, dict) else None
            history.append({"http": status, "step": step})
            if step in terminal:
                return {"final": True, "step": step, "data": data, "history": history}
            if i + 1 < attempts:
                time.sleep(interval)
        return {"final": False, "step": step, "data": {}, "history": history}


def main():
    """主函数 - 命令行界面"""
    import sys

    print("=" * 60)
    print("SheerID 学生身份验证工具 (Python版)")
    print("=" * 60)
    print()

    if len(sys.argv) > 1:
        url = sys.argv[1]
    else:
        url = input("请输入 SheerID 验证 URL: ").strip()

    if not url:
        print("❌ 错误: 未提供 URL")
        sys.exit(1)

    verification_id = SheerIDVerifier.parse_verification_id(url)
    if not verification_id:
        print("❌ 错误: 无效的验证 ID 格式")
        sys.exit(1)

    print(f"✅ 解析到验证 ID: {verification_id}")
    print()

    verifier = SheerIDVerifier(verification_id)
    result = verifier.verify()

    print()
    print("=" * 60)
    print("验证结果:")
    print("=" * 60)
    print(f"状态: {'✅ 成功' if result['success'] else '❌ 失败'}")
    print(f"消息: {result['message']}")
    if result.get("redirect_url"):
        print(f"跳转 URL: {result['redirect_url']}")
    print("=" * 60)

    return 0 if result["success"] else 1


if __name__ == "__main__":
    exit(main())
