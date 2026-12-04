import sys
sys.path.insert(0, '.')
from pathlib import Path
from one.img_generator import generate_image, DocumentType
out = Path(r'one-verify-tool/test_output/sheerid')
png = generate_image('Shangtian', 'Fei', '2565', doc_type=DocumentType.CLASS_SCHEDULE, university_key='psu')
p = out / 'class_schedule_src.png'
p.write_bytes(png)
print(f'class_schedule PNG: {p}  {len(png)/1024:.1f} KB')
