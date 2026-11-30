# C — Deployment pack: done

## สร้างแล้ว
- `Dockerfile` (python:3.12-slim, non-root, HOST/PORT env, `NO_LLM=1` ปิด AI, healthcheck /api/pack)
- `.dockerignore`, `deploy/requirements.txt` (boto3), `deploy/smoke_test.sh`
- `docs/09_DEPLOY.md` (ไทย: App Runner จาก GitHub เป็นทางหลัก, ECR container และ Render เป็นทางสำรอง, IAM role, env, ค่าใช้จ่าย, --no-llm, เช็กลิสต์ GitHub)
- `.gitignore` เพิ่ม .env, *.pem, *.key, .aws/, credentials, reports/

## ทดสอบแล้ว / ยังไม่ได้ทดสอบ
- ไม่มี Docker (`docker --version` ไม่พบ) → **ยังไม่ได้ build image**
- ยังไม่ได้รัน smoke_test.sh กับเซิร์ฟเวอร์ และยังไม่ได้ deploy
- Dockerfile ใช้แฟลก `--host/--port` ที่ serve.py มีอยู่แล้ว จึงไม่ต้องรองาน A
- Env `COMFORT_VISION_MODEL` / `COMFORT_TEXT_MODEL` ยังไม่ได้เทียบกับโค้ด (งาน A อาจใช้ชื่ออื่น)

## ผลสแกน repo
- ไม่พบ AWS key, token, private key (พบแค่ช่องรหัสผ่านใน mockup และคำว่า max_tokens)
- ไม่พบ path ส่วนตัว (/Users, /home)
- ไม่มี .env, ไม่มี LICENSE, git ยังไม่มี commit
- ไม่ได้ตรวจว่า serve.py จำกัดขนาดรูปหรือไม่ (ไม่ได้แตะ serve.py) ถ้าไม่มี ให้ใช้ --no-llm ตอนเปิดสาธารณะ

## ขั้นตอนที่คุณต้องทำเอง
1. ทำเช็กลิสต์ GitHub ใน docs/09_DEPLOY.md, เพิ่ม LICENSE, commit, push เป็น public
2. AWS: ขอสิทธิ์โมเดล Bedrock, สร้าง IAM role, ตั้ง AWS Budgets
3. สร้าง App Runner ตาม docs/09_DEPLOY.md
4. รัน `sh deploy/smoke_test.sh https://<url>` แล้วลองบนมือถือ
5. หลังประกวด Pause หรือ Delete service
