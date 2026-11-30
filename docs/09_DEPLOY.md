# 09 — วิธีเผยแพร่เป็น URL สาธารณะ (HTTPS) สำหรับกรรมการ

> สถานะ: ยังไม่ได้ทดสอบ deploy จริง และยังไม่ได้ build Docker image (เครื่องที่เตรียมไฟล์ไม่มี Docker) ทำตามขั้นตอนแล้วรัน smoke test เพื่อยืนยัน

## ทางหลัก: AWS App Runner จาก GitHub (ไม่ต้องใช้ Docker)
App Runner ให้ HTTPS ในตัว ไม่ต้องตั้งโดเมนหรือใบรับรอง

### ก่อนเริ่ม
1. ทำ "เช็กลิสต์ GitHub" ด้านล่างให้ครบ แล้ว push โค้ดขึ้น GitHub
2. ใน AWS Console เลือก region ที่ใช้ Bedrock ได้ แล้วไปที่ Bedrock → Model access เพื่อขอสิทธิ์โมเดลที่จะใช้
3. ตั้ง AWS Budgets แจ้งเตือนที่ 10 USD

### สร้าง IAM role ให้แอป (แทนการใส่ key)
1. IAM → Roles → Create role → Trusted entity: **Custom trust policy** ใส่:
```json
{"Version":"2012-10-17","Statement":[{"Effect":"Allow","Principal":{"Service":"tasks.apprunner.amazonaws.com"},"Action":"sts:AssumeRole"}]}
```
2. แนบ policy ให้เรียกโมเดลได้อย่างเดียว (ถ้ารู้ model ARN ให้แทน `*` ด้วย ARN นั้น):
```json
{"Version":"2012-10-17","Statement":[{"Effect":"Allow","Action":["bedrock:InvokeModel"],"Resource":"*"}]}
```
3. ตั้งชื่อ `comfort-router-instance-role`

> ห้ามใส่ AWS access key ในโค้ด, ไฟล์ `.env` ที่ commit, หรือ env var ของ App Runner. ใช้ role นี้เท่านั้น

### สร้าง service
1. App Runner → Create service → Source: **Source code repository** → เชื่อม GitHub → เลือก repo และ branch `main`
2. Runtime: **Python 3** · Build command: `pip install -r deploy/requirements.txt`
3. Start command: `python serve.py --host 0.0.0.0 --port 8080` · Port: `8080`
4. Environment variables:

| ชื่อ | ค่า | หมายเหตุ |
|---|---|---|
| `AWS_REGION` | เช่น `us-east-1` | region ของ Bedrock |
| `COMFORT_VISION_MODEL` | model id ที่ใช้อ่านรูป | ไม่ใส่ = ค่าเริ่มต้นของแอป |
| `COMFORT_TEXT_MODEL` | model id ที่ใช้ตอบข้อความ | ไม่ใส่ = ค่าเริ่มต้นของแอป |

5. Instance: 0.25 vCPU / 0.5 GB · Auto scaling: **Max size = 1, Max concurrency = 20** (กันค่าใช้จ่ายบาน)
6. Security → Instance role → `comfort-router-instance-role`
7. Health check: HTTP, path `/api/pack`
8. Create & deploy รอ 5–10 นาที ได้ URL `https://xxxx.awsapprunner.com`

### ตรวจหลัง deploy
```
sh deploy/smoke_test.sh https://xxxx.awsapprunner.com
```
ต้องเห็น `OK   /api/pack`, `OK   /api/routes?hour=14` และ `ALL PASS`. จากนั้นเปิด URL บนมือถือ ลองใช้จริง 1 รอบ รวมฟีเจอร์ AI

### ปิด AI (ทางสำรอง)
เมื่อ AI พัง หรือค่าใช้จ่ายเกิน: เปลี่ยน Start command เป็น
`python serve.py --host 0.0.0.0 --port 8080 --no-llm` แล้ว deploy ใหม่. แอปจะใช้ข้อมูลตัวอย่างและบอกผู้ใช้ตามจริง
(แบบ Docker: ตั้ง env `NO_LLM=1`)

## ค่าใช้จ่ายและการป้องกัน
- App Runner คิดเงินตามเวลาที่เปิดอยู่ (ราวหลักสิบดอลลาร์ต่อเดือน) และ Bedrock คิดต่อการเรียก รูปภาพแพงกว่าข้อความ
- เมื่อประกวดจบ: App Runner → Actions → **Pause** หรือ Delete
- Rate limit: App Runner ไม่มีในตัว. ใช้ Max size = 1 และ concurrency 20 ช่วยจำกัด. จำกัดต่อ IP ต้องใช้ AWS WAF (เสียเงินเพิ่ม) หรือทำในแอป
- ขนาดอัปโหลดรูป: ต้องมีเพดานใน `serve.py` (แนะนำไม่เกิน 5 MB). ถ้ายังไม่มี ให้ใช้ `--no-llm` ตอนเปิดสาธารณะ
- ถ้าห่วงค่าใช้จ่าย เปิด `--no-llm` ให้กรรมการ และเปิด AI เฉพาะตอนโชว์สด

## ทางสำรอง: Container (ใช้ Dockerfile)
1. เปิด AWS CloudShell (มี Docker) แล้ว clone repo
2. สร้าง ECR repo `comfort-router` แล้ว `docker build -t comfort-router .` และ push ตามคำสั่ง "View push commands" ใน ECR
3. App Runner → Source: Container registry (ECR) → port `8080` → ตั้ง env และ instance role เหมือนด้านบน

Render.com ก็ใช้ Dockerfile ได้ แต่ต้องใส่ AWS key เอง จึงไม่แนะนำสำหรับ Bedrock

## เช็กลิสต์ GitHub
- [ ] สร้าง repo แบบ **Public**
- [ ] README ส่วนบนสุด: ชื่อโปรเจกต์ 1 บรรทัด, ลิงก์ URL สด, ภาพหน้าจอหรือวิดีโอ, วิธีรัน (`python serve.py`), หมายเหตุว่า AI ใช้ Bedrock
- [ ] เพิ่มไฟล์ LICENSE (แนะนำ **MIT** หรือ Apache-2.0)
- [ ] `.gitignore` มี `.env`, `__pycache__/`, `*.pem` (เพิ่มแล้ว)
- [ ] ค้นหาความลับก่อน push: `git grep -nE "AKIA|secret|BEGIN .*PRIVATE"` ต้องไม่พบ key จริง
- [ ] ไม่มีรูปบุคคลจริงหรือข้อมูลส่วนตัวใน `data/` และ `assets/`
- [ ] repo ยังไม่มี commit: `git add` ไฟล์ที่ต้องการ แล้ว commit
- [ ] ตัดสินใจว่าจะเปิด `deck/`, `mockup/`, `kiro-pack/` สู่สาธารณะหรือไม่ (ไม่อยู่ใน Docker image แต่ยังอยู่ใน git)
