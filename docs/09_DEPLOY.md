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

Render.com ใช้ Dockerfile ได้ ดูหัวข้อ "GitHub Pages ใช้ไม่ได้" ด้านล่าง

## GitHub Pages ใช้ไม่ได้ (ต้องมี server Python + ความลับ AI) ทางเลือกที่แนะนำ

GitHub Pages โฮสต์ได้เฉพาะไฟล์หน้าเว็บคงที่ (static) แอปนี้ต้องมี server Python (`serve.py` ให้ `/api/*`) และการเรียก AI ต้องใช้ความลับของ AWS เบราว์เซอร์เก็บ AWS key ไม่ได้ เพราะใครเปิดดูโค้ดหน้าเว็บก็เห็น ดังนั้น backend ต้องอยู่ที่อื่น GitHub Pages ใช้ได้อย่างมากแค่เป็นหน้าแนะนำโครงการ (เช่นสไลด์ ภาพหน้าจอ ลิงก์ไปเดโมจริง)

ข้อมูลเรื่องราคา โควตา และการ sleep ของแต่ละเจ้า: **ตรวจจากหน้าราคาของผู้ให้บริการก่อนใช้** (ตารางนี้ไม่ใช่ตัวเลขยืนยัน)

| | Render | AWS App Runner | Fly.io |
| --- | --- | --- | --- |
| วิธี deploy | Docker web service ใช้ `Dockerfile` ใน repo เชื่อม GitHub แล้ว deploy อัตโนมัติเมื่อ push | จาก GitHub (ไม่ใช้ Docker) หรือ ECR ดูหัวข้อด้านบน | Docker ผ่าน `fly launch` / `fly deploy` ต้องติดตั้ง `flyctl` |
| ความลับ AI | env vars ตั้งในหน้า Dashboard (ไม่ commit) แต่ต้องใช้ AWS access key เพราะไม่มี IAM role แบบ AWS | ใช้ instance role ไม่ต้องมี key (ปลอดภัยกว่าสำหรับ Bedrock) | `fly secrets set` ต้องใช้ AWS access key เช่นกัน |
| ระดับฟรี | มี ถ้าไม่มีคนเข้าสักพักบริการจะ sleep และเปิดช้าครั้งแรก (cold start) ตรวจจากหน้าราคาของผู้ให้บริการก่อนใช้ | ไม่ฟรี คิดตามเวลาที่เปิด ตรวจจากหน้าราคาของผู้ให้บริการก่อนใช้ | ตรวจจากหน้าราคาของผู้ให้บริการก่อนใช้ |
| ข้อควรระวัง | **เปิดเว็บให้ตื่นก่อนขึ้นเวที** (warm up) เช่นเปิด `/api/pack` 1-2 นาทีก่อนเดโม | ตั้ง Max size = 1 กันค่าใช้จ่าย | ตรวจ region และการตั้งค่า port ให้ตรง `PORT` |

### ทางที่แนะนำ
- ถ้าต้องการ Bedrock จริงและปลอดภัยกว่า: **AWS App Runner + instance role** (ตามหัวข้อด้านบน)
- ถ้าต้องการ URL เร็วและง่าย จาก GitHub: **Render** ด้วย `render.yaml` ที่ root ของ repo สร้างบริการแล้วใส่ค่าความลับเองในหน้า Dashboard ถ้ายังไม่ใส่ key แอปทำงานได้ในโหมดสำรอง (ตั้ง `NO_LLM=1` เพื่อปิด AI ให้ชัด)

### ใช้ Render ด้วย render.yaml
1. push repo ขึ้น GitHub
2. Render → New → Blueprint → เลือก repo (ใช้ `render.yaml`)
3. ในหน้า Dashboard ของบริการ ใส่ค่า `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY` (สร้าง IAM user ที่มีสิทธิ์ `bedrock:InvokeModel` อย่างเดียว ตั้ง AWS Budgets แจ้งเตือน) ห้ามใส่ลงไฟล์ใน repo
4. ตรวจ: `sh deploy/smoke_test.sh https://<ชื่อบริการ>.onrender.com`
5. ก่อนเดโม เปิด URL ล่วงหน้าให้บริการตื่น แล้วทดสอบหนึ่งรอบ
6. จบการประกวด: Suspend หรือลบบริการ และลบ access key

> สถานะ: ยังไม่ได้ทดสอบ deploy บน Render จริง และไม่ได้ build Docker image ในเครื่องที่เตรียมไฟล์

## เช็กลิสต์ GitHub
- [ ] สร้าง repo แบบ **Public**
- [ ] README ส่วนบนสุด: ชื่อโปรเจกต์ 1 บรรทัด, ลิงก์ URL สด, ภาพหน้าจอหรือวิดีโอ, วิธีรัน (`python serve.py`), หมายเหตุว่า AI ใช้ Bedrock
- [ ] เพิ่มไฟล์ LICENSE (แนะนำ **MIT** หรือ Apache-2.0)
- [ ] `.gitignore` มี `.env`, `__pycache__/`, `*.pem` (เพิ่มแล้ว)
- [ ] ค้นหาความลับก่อน push: `git grep -nE "AKIA|secret|BEGIN .*PRIVATE"` ต้องไม่พบ key จริง
- [ ] ไม่มีรูปบุคคลจริงหรือข้อมูลส่วนตัวใน `data/` และ `assets/`
- [ ] repo ยังไม่มี commit: `git add` ไฟล์ที่ต้องการ แล้ว commit
- [ ] ตัดสินใจว่าจะเปิด `deck/`, `mockup/`, `kiro-pack/` สู่สาธารณะหรือไม่ (ไม่อยู่ใน Docker image แต่ยังอยู่ใน git)
