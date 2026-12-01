# GAMMA.LABS — תיק יכולות (מצגת גלילה)

מצגת־גלילה אינטראקטיבית של הסטודיו: קו אחד רציף שעובר בכל התחנות, והטקסט והמדיה נפתחים ממנו.

## הרצה

קובץ אחד, בלי התקנה ובלי build: פותחים את `index.html` בדפדפן, או מעלים אותו כמו שהוא ל־Vercel / כל אחסון סטטי.
הפונטים (Geist, Heebo) נטענים מ־Google Fonts.

## עריכת תוכן

כל התחנות יושבות ברשימה אחת בראש הסקריפט, `SLIDES`, שורה לכל תחנה:

- `kind:'event'` — אירוע של לקוח: `client`, `he:[שורה דקה, שורה עבה]`, ואופציונלי `logo`, `body`, `place`, `year`
- תחנת יכולת — `en`, `he`, `body`, ואופציונלי `project`, `client`, `year`
- לכל תחנה אפשר להוסיף מדיה. הקבצים יושבים בתיקייה `media/`, ובראש הרשימה יש שני קיצורים:
  `media:img('teder')` לתמונה `media/teder.jpg`, ו־`media:vid('kkl')` לווידאו `media/kkl.mp4` עם `media/kkl.jpg` כתמונת פתיחה
- וידאו מתנגן רק כשהוא על המסך, בלי סאונד ובלופ
- `lx` מיקום הקו באחוזים, `side` באיזה צד של הקו הטקסט, `ar` יחס המסגרת

מחיקת שורה מורידה תחנה; המונה מתעדכן לבד.

## גרסאות

כל גרסה היא קומיט בהיסטוריה של `main`. חזרה לגרסה: `git checkout <commit>`, למשל `git checkout 4f4dcf1`

| גרסה | commit | מה יש בה |
|---|---|---|
| v2 | `78db06e` | צוות, ארבעה מצבי צבע, רקע "בריכה" מטושטשת |
| v3 | `4f4dcf1` | חול: דפוס כלאדני מגרגרים, גרגרים על הקו, חשיפת תמונות בגרגרים |
| v4 | `0b1e50c` | גרגרים רכים עם עומק שדה, מתדללים מאחורי טקסט |
| v5 | `58c90d9` | ארבע תחנות אירועים של לקוחות, מקום ללוגו, 14 תחנות |
| v6 | ענף `claude/deck-updates` | מדיה אמיתית מה־Drive, 7 אירועים חדשים, 21 תחנות |

v1 (הגרסה הראשונה, בלי צוות ובלי רקע) לא נמצאת כאן; היא שמורה כדף נפרד ב־Claude.

## עוד לא נכנס

- לוגואים של הלקוחות
- מדיה לתחנות: הסתדרות העובדים, ארגון עובדי צה״ל, קולנוע גנרטיבי, סרט תדמית (אין להן חומר ב־Drive)
- וידאו במקום תמונה בשאר התחנות. כרגע וידאו: קק״ל, חתונה, תדר, Leaves. שאר הקליפים שנבחרו גדולים מ־10MB, ואי אפשר להוריד אותם דרך חיבור ה־Drive

- פרטי קשר בשקופית הסיום
- בורר הצבעים בפינה הוא כלי עבודה זמני

### קליפים שנבחרו ועוד לא נכנסו

כל אחד נבחר מתוך התיקייה של הפרויקט ב־Drive. הורדה: `https://drive.usercontent.google.com/download?id=<id>&export=download&confirm=t`

| תחנה (`media/<שם>.mp4`) | תיקייה | קובץ | id | MB |
|---|---|---|---|---|
| `herodion` | El borot Hamayim | `20260615_192944.mp4` | `1-cjLPsA_4V6XNQIS9r5dcReP8YRnJfyw` | 29 |
| `laylalavan25` | Layla Lavan | `20250828_214108.mp4` | `1Ghom_YINUWLLKDfTPa-iXC-lPnsH63HU` | 85 |
| `matana` | Matana Mountains | `20251226_203725.mp4` | `1eOwiKTXlDZnSTPjIP-luOd-IZ5IdHNRX` | 84 |
| `lucid` | GammaLabs_LucidDreams_Kesem | `KSM_9868.MP4` | `1rY8g1lZ4iy1uGO2BaRRIqAQvtCn9K0Y6` | 250 |
| `kesem` | Kesem Movie | `20260428_143130.mp4` | `1KNlbrIWWWyndzVRoofWPifwAltoV38bS` | 394 |
| `soho` | Soho House | `20260522_021441.mp4` | `1XZu_lk6CJPFp5rI0NAgcrliGHKRtvpv-` | 65 |
| `kipa` | Kipa Dome | `20260705_214837.mp4` | `1NlAnrmm2WJ5Vidl9umUEdGW7_q5VgpqT` | 64 |
| `laylalavan26` | Layla Lavan 26 | `20260625_231753.mp4` | `1aWGUs3BbbOsJ-Pn9fHFBlJ3BOC2mYY0b` | 45 |
| `metalpress` | MetalPress | `20251126_103458.mp4` | `1hLgHaL4XcEqdN7ZXx13SYXS3cde7b-np` | 135 |
| `kadoori` | Kadoori | `20260617_203115.mp4` | `107KqJShq9ILw1xMMIA2tMA5gxWFcYie2` | 25 |
| `malon` | Malon Pere | `20260601_005634.mp4` | `1KmiNVsxFVKyC4RZ1hjEx82TrhLsFtwzL` | 11 |
