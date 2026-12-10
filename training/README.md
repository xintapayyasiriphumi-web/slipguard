# SlipShield – การเทรนตัวตรวจจับ template สลิป / slip template training

`index.html` ไม่มีโมเดล deep learning. สิ่งที่ "เทรน" คือ 2 อย่างที่ฝังอยู่ใน `index.html`:

1. **ตัวจำแนก template** – nearest-exemplar (1-NN) บน feature ขนาด 145 มิติ จาก thumbnail 32×32
   (aspect, hue ของสีสด, luminance grid 8×8, ความเข้มขอบรายแถว) → `TPL_MODEL` / `detectTemplate()`
2. **กรอบเบลอของแต่ละ template** – ขอบนอกสุดของกรอบที่ติดป้ายไว้ทุกใบในกลุ่ม + margin → `LAYOUTS`

ผลต่อไปนี้วัดกับโค้ดจริงใน `index.html` (headless Chromium) ด้วยป้ายที่ติดด้วยตา (vision) บนสลิปจากโฟลเดอร์ "สลิปรวม":

| ชุดวัด | n | ชื่อผู้โอนถูกเบลอครบ | เลขรายการถูกเบลอครบ |
|---|---|---|---|
| โค้ดเดิม (กฎสี + กรอบ % ตายตัว) | 102 (ชุดสุดท้าย) | 30.4% | **0.0%** |
| โมเดลใหม่ (ฟิตจาก 232 ใบ) | 102 (ชุดสุดท้าย ไม่เคยใช้ปรับค่า) | **94.1%** | **95.1%** |

"ครบ" = กรอบเบลอครอบข้อความอย่างน้อย 98% ของพื้นที่ (ไม่ใช่ IoU: เบลอเกินแค่ไม่สวย แต่เบลอไม่ครบคือข้อมูลรั่ว)
จำแนก template ถูก 98.0% บน layout ที่รู้จัก (97/99) ค่าที่ ship อยู่ใน `index.html` ฟิตซ้ำด้วยข้อมูลทั้งหมด 331 ใบ
(รวมชุดสุดท้าย) จึงไม่มีชุดวัดอิสระของค่าที่ ship — ตัวเลขข้างบนเป็นของโมเดลก่อนฟิตซ้ำ

## ข้อจำกัด (อ่านก่อนใช้งานจริง)

- **~5% ของสลิปยังเบลอไม่ครบอย่างน้อยหนึ่งช่อง** อย่า export อัตโนมัติโดยไม่ดูตัวอย่าง ใช้ปุ่ม Show Zones / ลากกรอบตรวจก่อนเสมอ
- รู้จักเฉพาะ: KBank (2 แบบ), SCB, TrueMoney, Krungthai, Bangkok Bank, GSB. **Krungsri / KKP ยังไม่มีข้อมูล** (กรอบเดิมไม่ผ่านการตรวจ)
  ธนาคารที่ไม่รู้จัก (เช่น BAAC) จะถูกจับคู่กับ template ที่ใกล้สุดแล้วกรอบจะผิด — โค้ดจะเตือน "รูปแบบสลิปไม่คุ้นเคย" เมื่อระยะ > 0.5
  (ในชุดสุดท้ายเตือนครบ 3/3 ใบที่เป็นธนาคารไม่รู้จัก แต่เตือนเกินกับสลิปปกติอีก 5/102 ใบ)
  ระยะนี้ **ใช้จับ template ผิดไม่ได้** (จับได้ 1 ใน 6 ใน cross-validation)
- kbank แบบปกติ vs แบบ "เลขรายการท้ายสลิป" (K PLUS ธีม/MAKE) เป็นคู่ที่สลับกันบ่อยที่สุด
- ป้ายติดโดยโมเดล vision แล้วตรวจ overlay ด้วยตา ไม่ใช่ human annotation; กรอบที่ ship เป็นขอบนอกสุดจึงเบลอเกินจริงประมาณ 5–6 เท่าของพื้นที่ข้อความ
- `index.html` ใหญ่ขึ้นประมาณ 65 KB จาก exemplar ที่ฝังไว้

## เทรนซ้ำเมื่อมีสลิปใหม่

ข้อมูลจริงของลูกค้า **ห้าม commit** – ตั้ง `SLIP_WORK` เป็นโฟลเดอร์นอกรีโป

```bash
export SLIP_WORK=~/slip-work          # มี slips/ และ labels/*.jsonl
cd training
node dump_thumbs.js $SLIP_WORK/slips $SLIP_WORK/thumbs.json 32     # ต้องมี playwright
python3 build_model.py mymodel 'labels/*.jsonl:thumbs.json'
python3 patch_index.py mymodel ../index.html
node run_page.js $PWD/../index.html $SLIP_WORK/slips $SLIP_WORK/pred.json
python3 evaluate.py $SLIP_WORK/pred.json "my eval" 'labels/*.jsonl'
```

หนึ่งบรรทัดต่อสลิปใน `labels/*.jsonl`:
`{"title":"slip_1.jpg","width":1074,"height":1320,"bank":"kbank","screenshot_kind":"clean_slip","sender_box":[x0,y0,x1,y1],"ref_box":[...],"qr_box":[...]}`
พิกัดเป็นสัดส่วน 0–1 ของภาพ. `bank` ใช้ `kbank|scb|truemoney|krungthai|other:bangkok|other:gsb`;
kbank ที่ `ref_box` y0 ≥ 0.8 ถูกจัดเป็น template `kbank2`.
**ต้องวัดบนชุดที่แยกจากชุดที่ใช้ฟิตเสมอ** (ฟิตแล้ววัดบนชุดเดิมจะได้ ~100% ซึ่งไม่มีความหมาย)
