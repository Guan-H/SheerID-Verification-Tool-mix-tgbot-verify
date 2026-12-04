"""PNG 学生证生成模块 - Multi-University & Multi-Document Type Support

Supports:
- Multiple document types: Class Schedule, Tuition Receipt, Enrollment Verification
- Multiple universities: MIT, Stanford, Berkeley, CMU, Columbia, NYU, UMich, Georgia Tech
- Realistic screenshot effects: noise, blur, randomization
"""
import random
import re
import sys
import os
import hashlib
from datetime import datetime
from io import BytesIO
from pathlib import Path

# Add parent directory to path for utils imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from utils.document_templates import (
    DocumentType,
    get_random_university,
    generate_university_id,
    generate_university_email,
    get_random_major,
    get_random_term,
    get_random_courses,
    get_random_tuition_amount,
    get_tuition_breakdown,
    get_academic_year,
)
from utils.image_effects import (
    apply_all_effects,
    randomize_viewport,
    get_random_zoom,
)
from utils import university_registry as _ureg


# ---------------------------------------------------------------------------
# 内嵌资源：印章 / 签名
# ---------------------------------------------------------------------------
# 这套模板是 HTML→Playwright 渲染，没法直接调 PIL，所以把印章和签名渲染成
# PNG 后以 data URI 塞进 <img>。按学校缓存，一份文档只渲染一次。
_EMBED_CACHE: dict = {}


def _data_uri(png_bytes: bytes) -> str:
    import base64
    return "data:image/png;base64," + base64.b64encode(png_bytes).decode("ascii")


def _seal_uri(university_key: str) -> str:
    """该校印章 PNG 的 data URI；失败返回空串（模板会跳过 <img>）。"""
    key = (university_key or "").lower()
    if key in _EMBED_CACHE:
        return _EMBED_CACHE[key]
    uri = ""
    try:
        from utils.seal import render_institutional_seal
        spec = _ureg.get(key)
        if spec:
            img = render_institutional_seal(
                spec.legal_name.upper(), spec.short_name.upper(), spec.seal_initial,
                diameter=360, ink_rgb=_ureg.seal_ink_rgb(key), wear=0.30,
                seed=abs(hash(key)) % 65536,
            )
            buf = BytesIO()
            img.save(buf, "PNG")
            uri = _data_uri(buf.getvalue())
    except Exception:
        uri = ""
    _EMBED_CACHE[key] = uri
    return uri


def _signature_uri(name: str, university_key: str = "") -> str:
    """手写签名 PNG 的 data URI；失败返回空串。"""
    key = ("sig", name, university_key or "")
    if key in _EMBED_CACHE:
        return _EMBED_CACHE[key]
    uri = ""
    try:
        from utils.signature import render_signature
        img = render_signature(name, width=300, height=110,
                               seed=abs(hash((name, university_key))) % 65536)
        buf = BytesIO()
        img.save(buf, "PNG")
        uri = _data_uri(buf.getvalue())
    except Exception:
        uri = ""
    _EMBED_CACHE[key] = uri
    return uri


def _photo_uri(seed: str = "", photo=None, size=(360, 450)) -> str:
    """学生照片 PNG 的 data URI；照片池为空或显式传入的照片读不出来时返回空串。

    seed 用身份种子（identity['seed']），不用随机数：同一学生的学生证与在读
    证明必须贴同一张脸，两份材料互相矛盾是最容易被人工看出的一处。
    """
    from utils.photo_pool import photo_data_uri
    return photo_data_uri(seed=seed, size=size, path=photo)


def generate_class_schedule_html(first_name: str, last_name: str, university_key: str, university_config: dict,
                                 identity: dict | None = None, photo=None) -> str:
    """Generate Class Schedule HTML for a university

    identity: 可选，强制统一一份身份（student_id / email / major / term_tuple），
    让课表、学生证、回执印的是同一个人、同一个学号、同一个学期。
    """
    identity = identity or {}
    student_id = identity.get("student_id") or generate_university_id(university_key)
    email = identity.get("email") or generate_university_email(first_name, last_name, university_key)
    name = f"{first_name} {last_name}"
    date = datetime.now().strftime('%m/%d/%Y, %I:%M:%S %p')
    major = identity.get("major") or get_random_major()
    if identity.get("term_tuple"):
        term, term_dates = identity["term_tuple"]
    else:
        term, term_dates = get_random_term(university_key=university_key)
    # 必须传 university_key：否则回落旧课程库，PSU 的课表会印出
    # BIOL 1406 / HIST 1311 这类该校根本不存在的课号。
    # identity 里带 courses 时优先用它：这样同一单（同一 verificationId）重渲染
    # 出来的课表永远一样，不同单之间又互不相同——跨单比对时不会撞课。
    courses = identity.get("courses") or get_random_courses(
        count=random.randint(4, 6), university_key=university_key)
    
    primary_color = university_config['primary_color']
    secondary_color = university_config.get('secondary_color', '#6c757d')
    uni_name = university_config['name']
    system_name = university_config['system_name']
    logo_text = university_config['logo_text']

    # 头像：照片池里挑一张（按身份稳定），没有就整块省掉
    _avatar = _photo_uri(str(identity.get("seed") or "") or name, photo, size=(120, 120))
    _avatar_tag = f'<img class="avatar" src="{_avatar}" alt="">' if _avatar else ""
    
    # Generate course rows
    course_rows = ""
    for course in courses:
        course_rows += f"""
                <tr>
                    <td>{course['class_number']}</td>
                    <td class="course-code">{course['code']}</td>
                    <td class="course-title">{course['title']}</td>
                    <td>{course['time']}</td>
                    <td>{course['room']}</td>
                    <td>{course['units']}.00</td>
                </tr>"""
    
    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{system_name} - Student Schedule</title>
    <style>
        :root {{
            --primary-color: {primary_color};
            --secondary-color: {secondary_color};
            --bg-gray: #f4f4f4;
            --text-color: #333;
        }}

        body {{
            font-family: "Roboto", "Helvetica Neue", Helvetica, Arial, sans-serif;
            background-color: #e0e0e0;
            margin: 0;
            padding: 20px;
            color: var(--text-color);
            display: flex;
            justify-content: center;
        }}

        .viewport {{
            width: 100%;
            max-width: 1100px;
            background-color: #fff;
            box-shadow: 0 5px 20px rgba(0,0,0,0.15);
            min-height: 800px;
            display: flex;
            flex-direction: column;
        }}

        .header {{
            background-color: var(--primary-color);
            color: white;
            padding: 0 20px;
            height: 60px;
            display: flex;
            align-items: center;
            justify-content: space-between;
        }}

        .brand {{
            display: flex;
            align-items: center;
            gap: 15px;
        }}

        .logo {{
            font-family: "Georgia", serif;
            font-size: 20px;
            font-weight: bold;
            letter-spacing: 1px;
            border-right: 1px solid rgba(255,255,255,0.3);
            padding-right: 15px;
        }}

        .system-name {{
            font-size: 18px;
            font-weight: 300;
        }}

        .user-menu {{
            font-size: 14px;
            display: flex;
            align-items: center;
            gap: 20px;
        }}

        /* 门户截图右上角的学生头像：照片池里有照片才出现 */
        .avatar {{
            width: 28px;
            height: 28px;
            border-radius: 50%;
            object-fit: cover;
            border: 1px solid #d8d8d8;
            vertical-align: middle;
        }}

        .nav-bar {{
            background-color: #f8f8f8;
            border-bottom: 1px solid #ddd;
            padding: 10px 20px;
            font-size: 13px;
            color: #666;
            display: flex;
            gap: 20px;
        }}
        .nav-item {{ cursor: pointer; }}
        .nav-item.active {{ color: var(--primary-color); font-weight: bold; border-bottom: 2px solid var(--primary-color); padding-bottom: 8px; }}

        .content {{
            padding: 30px;
            flex: 1;
        }}

        .page-header {{
            display: flex;
            justify-content: space-between;
            align-items: flex-end;
            margin-bottom: 20px;
            border-bottom: 1px solid #eee;
            padding-bottom: 10px;
        }}

        .page-title {{
            font-size: 24px;
            color: var(--primary-color);
            margin: 0;
        }}

        .term-selector {{
            background: #fff;
            border: 1px solid #ccc;
            padding: 5px 10px;
            border-radius: 4px;
            font-size: 14px;
            color: #333;
            font-weight: bold;
        }}

        .student-card {{
            background: #fcfcfc;
            border: 1px solid #e0e0e0;
            padding: 15px;
            margin-bottom: 25px;
            display: grid;
            grid-template-columns: repeat(4, 1fr);
            gap: 20px;
            font-size: 13px;
        }}
        .info-label {{ color: #777; font-size: 11px; text-transform: uppercase; margin-bottom: 4px; }}
        .info-val {{ font-weight: bold; color: #333; font-size: 14px; }}
        .status-badge {{
            background-color: #e6fffa; color: #007a5e;
            padding: 4px 8px; border-radius: 4px; font-weight: bold; border: 1px solid #b2f5ea;
        }}

        .schedule-table {{
            width: 100%;
            border-collapse: collapse;
            font-size: 13px;
        }}

        .schedule-table th {{
            text-align: left;
            padding: 12px;
            background-color: #f0f0f0;
            border-bottom: 2px solid #ccc;
            color: #555;
        }}

        .schedule-table td {{
            padding: 15px 12px;
            border-bottom: 1px solid #eee;
        }}

        .course-code {{ font-weight: bold; color: var(--primary-color); }}
        .course-title {{ font-weight: 500; }}

        @media print {{
            body {{ background: white; padding: 0; }}
            .viewport {{ box-shadow: none; max-width: 100%; min-height: auto; }}
            .nav-bar {{ display: none; }}
            @page {{ margin: 1cm; size: landscape; }}
        }}
    </style>
</head>
<body>

<div class="viewport">
    <div class="header">
        <div class="brand">
            <div class="logo">{logo_text}</div>
            <div class="system-name">{system_name}</div>
        </div>
        <div class="user-menu">
            {_avatar_tag}
            <span>Welcome, <strong>{name}</strong></span>
            <span>|</span>
            <span>Sign Out</span>
        </div>
    </div>

    <div class="nav-bar">
        <div class="nav-item">Student Home</div>
        <div class="nav-item active">My Class Schedule</div>
        <div class="nav-item">Academics</div>
        <div class="nav-item">Finances</div>
        <div class="nav-item">Campus Life</div>
    </div>

    <div class="content">
        <div class="page-header">
            <h1 class="page-title">My Class Schedule</h1>
            <div class="term-selector">
                Term: <strong>{term}</strong> ({term_dates})
            </div>
        </div>

        <div class="student-card">
            <div>
                <div class="info-label">Student Name</div>
                <div class="info-val">{name}</div>
            </div>
            <div>
                <div class="info-label">Student ID</div>
                <div class="info-val">{student_id}</div>
            </div>
            <div>
                <div class="info-label">Academic Program</div>
                <div class="info-val">{major}</div>
            </div>
            <div>
                <div class="info-label">Enrollment Status</div>
                <div class="status-badge">✅ Enrolled</div>
            </div>
        </div>

        <div style="margin-bottom: 10px; font-size: 12px; color: #666; text-align: right;">
            Data retrieved: <span>{date}</span>
        </div>

        <table class="schedule-table">
            <thead>
                <tr>
                    <th width="10%">Class Nbr</th>
                    <th width="15%">Course</th>
                    <th width="35%">Title</th>
                    <th width="20%">Days & Times</th>
                    <th width="10%">Room</th>
                    <th width="10%">Units</th>
                </tr>
            </thead>
            <tbody>{course_rows}
            </tbody>
        </table>

        <div style="margin-top: 50px; border-top: 1px solid #ddd; padding-top: 10px; font-size: 11px; color: #888; text-align: center;">
            &copy; {datetime.now().year} {uni_name}. All rights reserved.<br>
            {system_name} is the student information system.
        </div>
    </div>
</div>

</body>
</html>
"""
    
    return html


def generate_tuition_receipt_html(first_name: str, last_name: str, university_key: str, university_config: dict,
                                  identity: dict | None = None) -> str:
    """Generate Tuition Receipt HTML for a university with detailed fee breakdown

    跟课表 / 学生证 / 在读证明共用同一份 identity：原来这里自己
    generate_university_id()，同一单的回执和课表学号不一样；而且
    get_random_term() 没传 university_key，学期是从别的学校库里抽的。
    """
    identity = identity or {}
    student_id = identity.get("student_id") or generate_university_id(university_key)
    name = f"{first_name} {last_name}"
    date = datetime.now().strftime('%m/%d/%Y, %I:%M:%S %p')
    major = identity.get("major") or get_random_major()
    if identity.get("term_tuple"):
        term, term_dates = identity["term_tuple"]
    elif identity.get("term_label"):
        term, term_dates = identity["term_label"], identity.get("term_dates", "")
    else:
        term, term_dates = get_random_term(university_key=university_key)
    academic_year = get_academic_year()
    
    # Get detailed tuition breakdown
    tuition_items = get_tuition_breakdown()
    total_amount = sum(amount for _, amount in tuition_items)
    
    primary_color = university_config['primary_color']
    uni_name = university_config['name']
    system_name = university_config['system_name']
    logo_text = university_config['logo_text']
    portal_name = university_config.get('portal_name', 'Student Accounts')
    
    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>{system_name} - Tuition Receipt</title>
    <style>
        body {{
            font-family: "Arial", sans-serif;
            background-color: #e5e5e5;
            margin: 0;
            padding: 20px;
            display: flex;
            justify-content: center;
        }}
        
        .receipt-container {{
            width: 850px;
            background: white;
            box-shadow: 0 4px 15px rgba(0,0,0,0.2);
            padding: 40px;
        }}
        
        .header {{
            border-bottom: 3px solid {primary_color};
            padding-bottom: 20px;
            margin-bottom: 30px;
        }}
        
        .logo {{
            font-size: 28px;
            font-weight: bold;
            color: {primary_color};
            margin-bottom: 5px;
        }}
        
        .uni-name {{
            font-size: 16px;
            color: #666;
        }}
        
        .receipt-title {{
            text-align: center;
            font-size: 24px;
            font-weight: bold;
            color: {primary_color};
            margin: 20px 0;
        }}
        
        .student-info {{
            background: #f9f9f9;
            padding: 20px;
            margin: 20px 0;
            border-left: 4px solid {primary_color};
        }}
        
        .info-row {{
            display: flex;
            margin: 8px 0;
        }}
        
        .info-label {{
            width: 180px;
            color: #666;
            font-weight: 500;
        }}
        
        .info-value {{
            color: #000;
            font-weight: 600;
        }}
        
        .charges-table {{
            width: 100%;
            border-collapse: collapse;
            margin: 30px 0;
        }}
        
        .charges-table th {{
            background: {primary_color};
            color: white;
            padding: 12px;
            text-align: left;
        }}
        
        .charges-table td {{
            padding: 12px;
            border-bottom: 1px solid #ddd;
        }}
        
        .total-row {{
            font-weight: bold;
            font-size: 18px;
            background: #f0f0f0;
        }}
        
        .paid-stamp {{
            text-align: center;
            margin: 30px 0;
        }}
        
        .stamp {{
            display: inline-block;
            border: 3px solid #28a745;
            color: #28a745;
            font-size: 32px;
            font-weight: bold;
            padding: 15px 40px;
            transform: rotate(-5deg);
        }}
        
        .footer {{
            margin-top: 40px;
            padding-top: 20px;
            border-top: 1px solid #ddd;
            font-size: 11px;
            color: #888;
            text-align: center;
        }}
    </style>
</head>
<body>

<div class="receipt-container">
    <div class="header">
        <div class="logo">{logo_text}</div>
        <div class="uni-name">{uni_name}</div>
        <div class="uni-name">{portal_name}</div>
    </div>
    
    <div class="receipt-title">OFFICIAL TUITION RECEIPT</div>
    
    <div class="student-info">
        <div class="info-row">
            <div class="info-label">Student Name:</div>
            <div class="info-value">{name}</div>
        </div>
        <div class="info-row">
            <div class="info-label">Student ID:</div>
            <div class="info-value">{student_id}</div>
        </div>
        <div class="info-row">
            <div class="info-label">Academic Program:</div>
            <div class="info-value">{major}</div>
        </div>
        <div class="info-row">
            <div class="info-label">Academic Year:</div>
            <div class="info-value">{academic_year}</div>
        </div>
        <div class="info-row">
            <div class="info-label">Term:</div>
            <div class="info-value">{term} ({term_dates})</div>
        </div>
        <div class="info-row">
            <div class="info-label">Receipt Date:</div>
            <div class="info-value">{date}</div>
        </div>
    </div>
    
    <table class="charges-table">
        <thead>
            <tr>
                <th>Description</th>
                <th style="text-align: right;">Amount</th>
            </tr>
        </thead>
        <tbody>
            {"".join(f'<tr><td>{item_name}</td><td style="text-align: right;">${amount:,.2f}</td></tr>' for item_name, amount in tuition_items)}
            <tr class="total-row">
                <td>TOTAL PAID</td>
                <td style="text-align: right;">${total_amount:,.2f}</td>
            </tr>
        </tbody>
    </table>
    
    <div class="paid-stamp">
        <div class="stamp">PAID IN FULL</div>
    </div>
    
    <div class="footer">
        <p>This is an official receipt issued by {uni_name}</p>
        <p>Generated: {date} | Document ID: RCP-{random.randint(100000, 999999)}</p>
        <p>&copy; {datetime.now().year} {uni_name}. All rights reserved.</p>
    </div>
</div>

</body>
</html>
"""
    
    return html


def generate_enrollment_verification_html(first_name: str, last_name: str, university_key: str, university_config: dict,
                                          identity: dict | None = None, photo=None) -> str:
    """Generate Enrollment Verification Letter HTML

    photo: 显式指定照片路径；不传就从 data/photos/ 照片池按身份种子稳定挑一张。

    身份必须跟课表 / 学生证共用同一份 identity：原来这里重新
    generate_university_id() / get_random_major() / get_random_term()，
    同一单生成的课表写 A431280475、在读证明写另一个学号 —— 两份材料放一起
    立刻对不上。identity 里有值就用 identity 的。
    """
    identity = identity or {}
    student_id = identity.get("student_id") or generate_university_id(university_key)
    name = f"{first_name} {last_name}"
    date = datetime.now().strftime('%B %d, %Y')
    major = identity.get("major") or get_random_major()
    if identity.get("term_tuple"):
        term, _term_dates = identity["term_tuple"]
    else:
        term, _term_dates = get_random_term(university_key=university_key)
    
    primary_color = university_config['primary_color']
    uni_name = university_config['name']
    logo_text = university_config['logo_text']

    # 学校真实联系方式：注册表里有就用真的，没有就整句省掉，
    # 绝不再打印 "(555) 123-4567" 这种一眼假的占位号码。
    _spec = _ureg.get(university_key) if university_key else None
    _phone = getattr(_spec, "phone", "") if _spec else ""
    if _phone:
        _contact_line = (f"Should you require any additional information, please contact "
                         f"our office at registrar@{university_config['email_domain']} "
                         f"or call {_phone}.")
    else:
        _contact_line = (f"Should you require any additional information, please contact "
                         f"our office at registrar@{university_config['email_domain']}.")

    # 毕业时间必须晚于所验证的学期，不能出现“在读 Fall 2026、2026 年 5 月已毕业”。
    # identity 里有 graduation 就用它（学生证 / 课表同源），否则按学期 +2 年推。
    _ym = re.search(r"(\d{4})", term or "")
    _grad = identity.get("graduation") or (
        f"May {int(_ym.group(1)) + 2}" if _ym else f"May {datetime.now().year + 2}")

    # 印章与签名：签名名字和下面 .signature-name 必须同一个人。
    # 用哈希定人而不是 random.choice：同一所学校永远同一位注册办主任签名。
    # 原来每次渲染随机换人 —— 同一学生的学生证和在读证明贴的不是同一个签名，
    # 重新生成一次连签字人都变，并排比对时最容易看破。
    _REGISTRARS = ['Dr. Sarah Johnson', 'Dr. Michael Chen', 'Dr. Jennifer Williams']
    registrar = (identity or {}).get("registrar") or _REGISTRARS[
        int(hashlib.md5((university_key or "").encode()).hexdigest(), 16) % len(_REGISTRARS)]
    _seal = _seal_uri(university_key) if university_key else ""
    _sig = _signature_uri(registrar, university_key or "")
    _seal_tag = f'<img class="seal" src="{_seal}" alt="">' if _seal else ""
    _sig_tag = f'<img class="sig-img" src="{_sig}" alt="">' if _sig else ""

    # 学生照片：池子里有照片就贴，没有就整块省掉（空 <img> 会变成破图标）
    _photo_seed = str((identity or {}).get("seed") or "") or f"{first_name} {last_name}"
    _photo = _photo_uri(_photo_seed, photo, size=(360, 450))
    _photo_tag = (
        f'<div class="photo-box"><img class="photo" src="{_photo}" alt="">'
        f'<div class="photo-cap">Student Photograph</div></div>'
    ) if _photo else ""

    # 学分总数跟课表同源：identity["courses"] 是这一单实际排的课，
    # 凭空 random.randint 会和课表 Units 列对不上。
    _courses = identity.get("courses") or []
    units = sum(int(c.get("units") or 0) for c in _courses) or random.randint(12, 18)
    enrollment_status = "Full-time" if units >= 12 else "Part-time"
    
    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>Enrollment Verification</title>
    <style>
        body {{
            font-family: "Times New Roman", Times, serif;
            background-color: #e8e8e8;
            margin: 0;
            padding: 30px;
            display: flex;
            justify-content: center;
        }}
        
        .letter-container {{
            width: 800px;
            background: white;
            box-shadow: 0 3px 20px rgba(0,0,0,0.15);
            padding: 60px;
        }}
        
        .letterhead {{
            text-align: center;
            border-bottom: 2px solid {primary_color};
            padding-bottom: 25px;
            margin-bottom: 40px;
        }}
        
        .logo {{
            font-size: 32px;
            font-weight: bold;
            color: {primary_color};
            letter-spacing: 2px;
        }}
        
        .uni-name {{
            font-size: 18px;
            color: #333;
            margin: 10px 0;
        }}
        
        .office {{
            font-size: 14px;
            color: #666;
            margin-top: 5px;
        }}
        
        .letter-date {{
            margin: 30px 0;
            color: #333;
        }}
        
        .letter-title {{
            font-size: 20px;
            font-weight: bold;
            color: {primary_color};
            text-align: center;
            margin: 30px 0;
        }}
        
        .letter-body {{
            line-height: 1.8;
            color: #333;
            font-size: 14px;
        }}
        
        .student-details {{
            background: #f9f9f9;
            border-left: 4px solid {primary_color};
            padding: 20px;
            margin: 25px 0;
            display: flex;
            gap: 18px;
            align-items: flex-start;
        }}

        .details-col {{
            flex: 1 1 auto;
            min-width: 0;
        }}

        .photo-box {{
            flex: 0 0 auto;
            width: 108px;
            text-align: center;
        }}

        .photo-box .photo {{
            display: block;
            width: 108px;
            height: 135px;
            object-fit: cover;
            border: 1px solid #ccc;
            background: #fff;
        }}

        .photo-cap {{
            font-size: 9px;
            color: #777;
            margin-top: 3px;
            letter-spacing: 0.3px;
        }}
        
        .detail-row {{
            display: flex;
            margin: 8px 0;
        }}
        
        .detail-label {{
            width: 200px;
            font-weight: 600;
        }}
        
        .signature-block {{
            margin-top: 60px;
            position: relative;
        }}
        
        .sig-img {{
            display: block;
            width: 260px;
            margin: 0 0 -46px 10px;
        }}
        
        .seal {{
            position: absolute;
            right: -10px;
            top: -30px;
            width: 150px;
            opacity: 0.92;
            transform: rotate(-6deg);
        }}
        
        .signature-line {{
            border-top: 2px solid #000;
            width: 300px;
            margin-top: 50px;
        }}
        
        .signature-name {{
            font-weight: bold;
            margin-top: 5px;
        }}
        
        .signature-title {{
            color: #666;
            font-size: 13px;
        }}
        
        .footer {{
            margin-top: 50px;
            padding-top: 20px;
            border-top: 1px solid #ddd;
            font-size: 11px;
            color: #888;
            text-align: center;
        }}

        /* ── 打印样式（Chromium page.pdf）──────────────────────────────
           这套样式原本只按屏幕设计：body 30px 内边距 + 灰底，容器固定
           800px 宽 + 60px 内边距 = 920px。Letter 纸 0.4in 边距只剩 739px
           可打印宽度，内容比纸宽 → 浏览器按高度分页；Signature 块正好压在
           分页线上，position:absolute 的印章被分页切成两半，正文也被切成
           两页。下面把版面收进一页 Letter，并禁止关键块被切开。 */
        @page {{
            size: Letter;
            margin: 0.5in 0.55in;
        }}

        @media print {{
            body {{
                background: #fff;
                padding: 0;
                display: block;
            }}
            .letter-container {{
                width: auto;
                padding: 0;
                box-shadow: none;
            }}
            .letter-body {{ line-height: 1.6; }}
            .letter-body p {{ margin: 0 0 10px; }}
            .letterhead {{ margin-bottom: 22px; padding-bottom: 16px; }}
            .letter-date {{ margin: 14px 0; }}
            .letter-title {{ margin: 18px 0; }}
            .student-details {{ padding: 14px; margin: 16px 0; }}
            .signature-block {{ margin-top: 34px; }}
            .footer {{ margin-top: 26px; padding-top: 14px; }}
            /* 分页保护：这些块被切开时，章 / 签名 / 页脚会各半个出现在两页 */
            .letterhead, .student-details, .signature-block, .footer {{
                break-inside: avoid;
                page-break-inside: avoid;
            }}
            .seal {{ right: 0; top: -26px; }}
        }}
    </style>
</head>
<body>

<div class="letter-container">
    <div class="letterhead">
        <div class="logo">{logo_text}</div>
        <div class="uni-name">{uni_name}</div>
        <div class="office">Office of the Registrar</div>
    </div>
    
    <div class="letter-date">{date}</div>
    
    <div class="letter-title">OFFICIAL ENROLLMENT VERIFICATION</div>
    
    <div class="letter-body">
        <p>To Whom It May Concern:</p>
        
        <p>This letter serves as official verification that the student named below is currently enrolled at {uni_name}.</p>
        
        <div class="student-details">
          <div class="details-col">
            <div class="detail-row">
                <div class="detail-label">Student Name:</div>
                <div>{name}</div>
            </div>
            <div class="detail-row">
                <div class="detail-label">Student ID:</div>
                <div>{student_id}</div>
            </div>
            <div class="detail-row">
                <div class="detail-label">Academic Program:</div>
                <div>{major}</div>
            </div>
            <div class="detail-row">
                <div class="detail-label">Current Term:</div>
                <div>{term}</div>
            </div>
            <div class="detail-row">
                <div class="detail-label">Enrollment Status:</div>
                <div>{enrollment_status} ({units} units)</div>
            </div>
            <div class="detail-row">
                <div class="detail-label">Expected Graduation:</div>
                <div>{_grad}</div>
            </div>
          </div>
          {_photo_tag}
        </div>
        
        <p>This document is issued in response to a request made by the above-named student. The information contained herein is true and accurate to the best of our knowledge as of the date of this letter.</p>
        
        <p>{_contact_line}</p>
    </div>
    
    <div class="signature-block">
        {_sig_tag}
        <div class="signature-line"></div>
        <div class="signature-name">{registrar}</div>
        <div class="signature-title">University Registrar</div>
        {_seal_tag}
    </div>
    
    <div class="footer">
        <p>This is an official document issued by {uni_name}</p>
        <p>Document Verification Code: ENV-{random.randint(100000, 999999)}</p>
        <p>&copy; {datetime.now().year} {uni_name}. All rights reserved.</p>
    </div>
</div>

</body>
</html>
"""
    
    return html


def generate_html(first_name: str, last_name: str, doc_type: DocumentType = None, university_key: str = None,
                  identity: dict | None = None, photo=None) -> str:
    """
    Generate HTML for student verification document

    Args:
        first_name: Student first name
        last_name: Student last name
        doc_type: Document type (if None, randomly selected)
        university_key: University key (if None, randomly selected)
        photo: 显式指定学生照片路径；None = 从 data/photos/ 照片池按身份挑

    Returns:
        HTML string
    """
    # Randomly select document type if not provided
    if doc_type is None:
        doc_type = random.choice([
            DocumentType.CLASS_SCHEDULE,
            DocumentType.CLASS_SCHEDULE,  # Give class schedule higher weight
            DocumentType.TUITION_RECEIPT,
            DocumentType.ENROLLMENT_VERIFICATION,
        ])
    
    # Randomly select university if not provided
    if university_key is None:
        university_key, university_config = get_random_university()
    else:
        from utils.document_templates import UNIVERSITIES
        university_config = UNIVERSITIES[university_key]
    
    # Generate appropriate HTML based on document type
    if doc_type == DocumentType.CLASS_SCHEDULE:
        return generate_class_schedule_html(first_name, last_name, university_key, university_config,
                                            identity=identity, photo=photo)
    elif doc_type == DocumentType.TUITION_RECEIPT:
        return generate_tuition_receipt_html(first_name, last_name, university_key, university_config,
                                             identity=identity)
    elif doc_type == DocumentType.ENROLLMENT_VERIFICATION:
        return generate_enrollment_verification_html(first_name, last_name, university_key, university_config,
                                                     identity=identity, photo=photo)
    else:
        # Default to class schedule
        return generate_class_schedule_html(first_name, last_name, university_key, university_config,
                                            identity=identity, photo=photo)


def generate_image(first_name: str, last_name: str, school_id: str = None, doc_type: DocumentType = None,
                   university_key: str = None, identity: dict | None = None, photo=None) -> bytes:
    """
    Generate student verification document PNG with realistic effects
    
    Args:
        first_name: Student first name
        last_name: Student last name
        school_id: (Deprecated, kept for compatibility)
        doc_type: Document type (if None, randomly selected)
        university_key: Institution key from utils.document_templates.UNIVERSITIES.
            Pass the SAME institution you declare as `organization` in the SheerID
            payload — otherwise the document names one school while the claim names
            another, which is the single most detectable inconsistency.
            If None, a random institution is chosen (legacy behaviour).
        
    Returns:
        PNG image bytes
    """
    try:
        from playwright.sync_api import sync_playwright
        
        # Generate HTML
        html_content = generate_html(first_name, last_name, doc_type=doc_type,
                                     university_key=university_key, identity=identity, photo=photo)
        
        # Get randomized viewport and zoom
        viewport = randomize_viewport()
        zoom = get_random_zoom()
        
        # Use Playwright to screenshot
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page(viewport={'width': viewport[0], 'height': viewport[1]})
            
            # Set zoom level
            page.set_content(html_content, wait_until='load')
            page.evaluate(f'document.body.style.zoom = "{zoom}"')
            page.wait_for_timeout(500)  # Wait for styles to load
            
            screenshot_bytes = page.screenshot(type='png', full_page=True)
            browser.close()
        
        # Apply realistic screenshot effects
        screenshot_bytes = apply_all_effects(
            screenshot_bytes,
            noise_intensity=random.uniform(0.008, 0.015),
            blur_radius=random.uniform(0.25, 0.4),
            brightness_variation=True
        )
        
        return screenshot_bytes
        
    except ImportError:
        raise Exception("需要安装 playwright: pip install playwright && playwright install chromium")
    except Exception as e:
        raise Exception(f"生成图片失败: {str(e)}")


def generate_pdf(first_name: str, last_name: str, school_id: str = None,
                 doc_type: DocumentType = None, university_key: str = None,
                 identity: dict | None = None, photo=None) -> bytes:
    """和 generate_image 同样的 HTML，但用 Chromium 打印成真正的 PDF。

    为什么需要它：后台把 ENROLLMENT_VERIFICATION 命名成 `*.pdf`，而 generate_image
    只会返回 PNG —— 结果磁盘上是「PNG 内容 + .pdf 后缀」，浏览器当 PDF 打开直接
    白屏报错（`/static/.../enrollment_verification.pdf` 打不开就是这么来的）。
    走 page.pdf() 得到的是带真实文字层的 PDF，比把位图塞进 PDF 更耐看。
    """
    try:
        from playwright.sync_api import sync_playwright

        html_content = generate_html(first_name, last_name, doc_type=doc_type,
                                     university_key=university_key, identity=identity, photo=photo)
        pdf_bytes = b""
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()
            page.set_content(html_content, wait_until='load')
            page.emulate_media(media='print')      # 与模板里的 @media print 一致
            page.wait_for_timeout(500)
            # 单页保证：@page 已把版面收进一页 Letter，但字体缺失 / 校名过长时
            # 仍可能溢出。逐级缩小重排，绝不静默产出被切成两段的公文。
            for scale in (1.0, 0.94, 0.88):
                pdf_bytes = page.pdf(format='Letter', print_background=True,
                                     prefer_css_page_size=True, scale=scale)
                if _pdf_page_count(pdf_bytes) <= 1:
                    break
                print(f"Warning: 文档排到了 {_pdf_page_count(pdf_bytes)} 页，"
                      f"按 scale={scale} 重排")
            browser.close()
        if not pdf_bytes.startswith(b'%PDF-'):
            raise Exception("Chromium 没有返回 PDF 内容")
        return pdf_bytes

    except ImportError:
        raise Exception("需要安装 playwright: pip install playwright && playwright install chromium")
    except Exception as e:
        raise Exception(f"生成 PDF 失败: {str(e)}")


# Backward compatibility functions
def _pdf_page_count(blob: bytes) -> int:
    """数 PDF 页数；没有 pymupdf 时退回数 /Type /Page 对象。"""
    try:
        import pymupdf
        with pymupdf.open(stream=blob, filetype="pdf") as doc:
            return doc.page_count
    except Exception:                                  # noqa: BLE001
        return max(blob.count(b"/Type /Page") - blob.count(b"/Type /Pages"), 1)


def generate_psu_id():
    """Deprecated: Use generate_university_id() instead"""
    return generate_university_id('psu')


def generate_psu_email(first_name, last_name):
    """Deprecated: Use generate_university_email() instead.

    修复：原实现固定走 'mit' → 每次都是 jsmith@mit.edu（域名与申报的 PSU 不符，
    且同一姓名永远得到同一个地址）。现在按 PSU 的 Access Account 规则生成。
    """
    return generate_university_email(first_name, last_name, 'psu')


if __name__ == '__main__':
    # Test code
    import io
    
    # Fix Windows console encoding
    if sys.platform == 'win32':
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    
    print("测试多大学、多文档类型图片生成...")
    
    first_name = "John"
    last_name = "Smith"
    
    print(f"姓名: {first_name} {last_name}\n")
    
    # Test different document types
    doc_types = [
        DocumentType.CLASS_SCHEDULE,
        DocumentType.TUITION_RECEIPT,
        DocumentType.ENROLLMENT_VERIFICATION,
    ]
    
    for i, doc_type in enumerate(doc_types):
        try:
            print(f"生成 {doc_type.value}...")
            img_data = generate_image(first_name, last_name, doc_type=doc_type)
            
            filename = f'test_{doc_type.value}.png'
            with open(filename, 'wb') as f:
                f.write(img_data)
            
            print(f"✓ 图片生成成功! 大小: {len(img_data)} bytes")
            print(f"✓ 已保存为 {filename}\n")
            
        except Exception as e:
            print(f"✗ 错误: {e}\n")
