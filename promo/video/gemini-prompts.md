# أوامر Gemini لصور فيديو دولاب / Gemini prompts for the DOLAB video

الهدف: صور واقعية لرنا وخالد بالملامح نفسها في كل لقطة، يبني منها Claude الفيديو. الحركة والبطاقات والترجمة والأصوات تُضاف في الكود، فلا تحتاج الصور أي نص.

## طريقة العمل (اقرأها أولاً)

1. **ابدأ بالشخصيات (الخطوة أ).** ولّد صورة مرجعية لكل شخصية. أعد التوليد حتى تعجبك، ثم احفظ الصورة المختارة.
2. **في كل لقطة (الخطوة ب):** ارفع الصورة المرجعية للشخصية، أو صورتي رنا وخالد معاً في اللقطات المشتركة، ثم الصق الأمر. هذا ما يجعل الوجه نفسه يتكرر.
3. **افتح محادثة جديدة كل بضع لقطات** إن بدأت الملامح تتغير، وارفع الصورة المرجعية من جديد.
4. **ارفض أي صورة فيها:** كتابة أو شعار أو علامة مائية، أو وجه مختلف، أو يد مشوهة، أو أطفال.
5. **احفظ كل صورة باسم اللقطة** (مثل `cafe-wide.jpg`) بأعلى دقة، ثم أرسلها كلها لـ Claude.

الأوامر بالإنجليزية لأن نماذج الصور تتبعها بدقة أكبر. انسخ كل أمر كما هو.

### جملة ثابتة في آخر كل أمر

كل أمر في الخطوة ب ينتهي بهذه الجملة، وهي مكتوبة فيه. لا تحذفها:

```
Vertical 9:16 photo, photorealistic, natural warm cinematic light, shallow depth of field. Keep the top 15% and bottom 20% of the frame free of faces and important detail. No text, no letters, no logos, no watermark, no children. Phone screens face away from the camera.
```

---

## الخطوة أ: الشخصيات

### رنا (Rana)

```
Character reference photo. Rana: a Sudanese woman, about 28, warm brown skin, soft round face, dark brown eyes, gentle natural smile, light makeup. She always wears a neatly wrapped hijab that covers her hair completely. Here: a cream hijab and a dusty-rose long dress. Plain light-grey studio background, full body and a close-up of her face side by side. Photorealistic, natural light. No text, no logos.
```

### خالد (Khaled)

```
Character reference photo. Khaled: a Sudanese man, about 30, deep brown skin, short neat black hair, short well-groomed beard, warm confident smile. Here: a navy blazer over a white shirt, beige trousers, a small dusty-rose pocket square. Plain light-grey studio background, full body and a close-up of his face side by side. Photorealistic, natural light. No text, no logos.
```

### لميس، صديقة رنا (Lamees)

```
Character reference photo. Lamees: an Arab woman, about 28, light brown skin, shoulder-length curly dark hair (no hijab), lively expressive face, small hoop earrings, mustard-yellow sweater. Plain light-grey studio background, full body and a close-up of her face side by side. Photorealistic, natural light. No text, no logos.
```

### المندوب (Courier)

```
Character reference photo. A friendly delivery courier, about 30, brown skin, clean-shaven, plain dark-grey polo shirt and a plain dark-grey cap with no logo or text, carrying a plain matte black box. Plain light-grey studio background, full body. Photorealistic. No text, no logos.
```

---

## الخطوة ب: اللقطات بترتيب القصة

ارفع صورة الشخصية المرجعية مع كل أمر. «المرجع» تحت كل عنوان يقول أي صورة ترفع.

### ١. الحيرة (0–11 ث)

**`rana-room`**، المرجع: رنا

```
The same woman as in the reference photo, same face, same hijab style (here a lime-green hijab and an orange casual dress). Evening in her bedroom: she stands in front of an open wardrobe overflowing with colourful clothes, holding a purple dress on a hanger, looking puzzled. More clothes piled on the bed. Medium-wide shot, she is in the centre. Vertical 9:16 photo, photorealistic, natural warm cinematic light, shallow depth of field. Keep the top 15% and bottom 20% of the frame free of faces and important detail. No text, no letters, no logos, no watermark, no children. Phone screens face away from the camera.
```

**`khaled-room`**، المرجع: خالد

```
The same man as in the reference photo, same face (here a red shirt, a yellow tie, green trousers: a clashing outfit). Evening in his bedroom, in front of an open closet full of shirts; he holds two shirts on hangers, one in each hand, frowning, unsure which to choose. Medium shot, he is in the centre. Vertical 9:16 photo, photorealistic, natural warm cinematic light, shallow depth of field. Keep the top 15% and bottom 20% of the frame free of faces and important detail. No text, no letters, no logos, no watermark, no children. Phone screens face away from the camera.
```

### ٢. المكالمة (11–27 ث)

**`rana-call`**، المرجع: رنا

```
The same woman as in the reference photo, same face and hijab style (lime-green hijab, orange dress). In her bedroom by the messy wardrobe, holding a phone to her ear, worried expression, free hand on her forehead. Medium close-up. Vertical 9:16 photo, photorealistic, natural warm cinematic light, shallow depth of field. Keep the top 15% and bottom 20% of the frame free of faces and important detail. No text, no letters, no logos, no watermark, no children. Phone screens face away from the camera.
```

**`lamees-call`**، المرجع: لميس

```
The same woman as in the reference photo, same face and curly hair. Sitting on a sofa in a cosy living room, phone to her ear, smiling confidently as if giving good advice. Medium close-up. Vertical 9:16 photo, photorealistic, natural warm cinematic light, shallow depth of field. Keep the top 15% and bottom 20% of the frame free of faces and important detail. No text, no letters, no logos, no watermark, no children. Phone screens face away from the camera.
```

**`rana-relief`**، المرجع: رنا

```
The same woman as in the reference photo, same face and hijab style (lime-green hijab, orange dress). Ending a phone call in her bedroom, relieved and smiling, holding the phone in front of her. Medium close-up. Vertical 9:16 photo, photorealistic, natural warm cinematic light, shallow depth of field. Keep the top 15% and bottom 20% of the frame free of faces and important detail. No text, no letters, no logos, no watermark, no children. Phone screens face away from the camera.
```

### ٣. التطبيق (27–35 ث)

**`rana-phone`**، المرجع: رنا

```
The same woman as in the reference photo, same face and hijab style. Sitting on her bed, looking at her phone with an excited, delighted face. Medium close-up from slightly in front. Vertical 9:16 photo, photorealistic, natural warm cinematic light, shallow depth of field. Keep the top 15% and bottom 20% of the frame free of faces and important detail. No text, no letters, no logos, no watermark, no children. Phone screens face away from the camera.
```

**`khaled-phone`**، المرجع: خالد

```
The same man as in the reference photo, same face. At his desk at night, scrolling on his phone, curious and interested expression. Medium close-up. Vertical 9:16 photo, photorealistic, natural warm cinematic light, shallow depth of field. Keep the top 15% and bottom 20% of the frame free of faces and important detail. No text, no letters, no logos, no watermark, no children. Phone screens face away from the camera.
```

### ٤. المقهى (35–48 ث)، المرجع: صورتا رنا وخالد معاً

لابد أن يطابق اللبس ما في الصور المرجعية: رنا بفستان وردي غامق وحجاب كريمي، وخالد بسترة كحلية ومنديل جيب وردي. هذا التطابق هو نكتة القصة.

**`cafe-wide`**

```
The same woman and the same man as in the two reference photos, same faces and same outfits (she: cream hijab, dusty-rose long dress; he: navy blazer, white shirt, beige trousers, dusty-rose pocket square). Their outfits match by chance. Sitting together at a small round table in a warm, cosy café in the evening, coffee cups on the table, both laughing. Medium-wide shot, both in the centre. Vertical 9:16 photo, photorealistic, natural warm cinematic light, shallow depth of field. Keep the top 15% and bottom 20% of the frame free of faces and important detail. No text, no letters, no logos, no watermark, no children. Phone screens face away from the camera.
```

**`cafe-khaled`**

```
Same café, same evening, same man and outfit as in the reference photo. Close-up of him across the table, grinning playfully as he tells a joke, one eyebrow raised. The woman's shoulder in a dusty-rose dress is softly out of focus in the foreground. Vertical 9:16 photo, photorealistic, natural warm cinematic light, shallow depth of field. Keep the top 15% and bottom 20% of the frame free of faces and important detail. No text, no letters, no logos, no watermark, no children. Phone screens face away from the camera.
```

**`cafe-rana`**

```
Same café, same evening, same woman, hijab and outfit as in the reference photo. Close-up of her blushing and smiling shyly, looking down, one hand lightly near her cheek. Vertical 9:16 photo, photorealistic, natural warm cinematic light, shallow depth of field. Keep the top 15% and bottom 20% of the frame free of faces and important detail. No text, no letters, no logos, no watermark, no children. Phone screens face away from the camera.
```

### ٥. المناسبات (48–69 ث)

**`khaled-formal`**، المرجع: خالد

```
The same man as in the reference photo, same face. Charcoal-grey suit, white shirt, burgundy tie, holding a leather briefcase, in a bright modern office lobby, confident smile. Medium shot. Vertical 9:16 photo, photorealistic, natural warm cinematic light, shallow depth of field. Keep the top 15% and bottom 20% of the frame free of faces and important detail. No text, no letters, no logos, no watermark, no children. Phone screens face away from the camera.
```

**`khaled-traditional`**، المرجع: خالد

```
The same man as in the reference photo, same face. Traditional Sudanese dress: a bright white jalabiya, a white emma turban and a white shawl over one shoulder, at an outdoor evening celebration with string lights, joyful smile. Medium shot. Vertical 9:16 photo, photorealistic, natural warm cinematic light, shallow depth of field. Keep the top 15% and bottom 20% of the frame free of faces and important detail. No text, no letters, no logos, no watermark, no children. Phone screens face away from the camera.
```

**`khaled-festive`**، المرجع: خالد

```
The same man as in the reference photo, same face. An emerald-green velvet blazer over a black shirt, at a stylish evening party with warm bokeh lights, laughing. Medium shot. Vertical 9:16 photo, photorealistic, natural warm cinematic light, shallow depth of field. Keep the top 15% and bottom 20% of the frame free of faces and important detail. No text, no letters, no logos, no watermark, no children. Phone screens face away from the camera.
```

**`rana-formal`**، المرجع: رنا

```
The same woman as in the reference photo, same face, hijab covering her hair. A navy-blue tailored jacket and a long navy skirt, a navy hijab, holding a folder, in a bright modern office, confident smile. Medium shot. Vertical 9:16 photo, photorealistic, natural warm cinematic light, shallow depth of field. Keep the top 15% and bottom 20% of the frame free of faces and important detail. No text, no letters, no logos, no watermark, no children. Phone screens face away from the camera.
```

**`rana-traditional`**، المرجع: رنا

```
The same woman as in the reference photo, same face. A traditional Sudanese toub in warm orange with a subtle pattern, wrapped over her head and body as a toub is worn, gold bracelets, at an outdoor evening celebration with string lights, joyful smile. Medium shot. Vertical 9:16 photo, photorealistic, natural warm cinematic light, shallow depth of field. Keep the top 15% and bottom 20% of the frame free of faces and important detail. No text, no letters, no logos, no watermark, no children. Phone screens face away from the camera.
```

**`rana-festive`**، المرجع: رنا

```
The same woman as in the reference photo, same face, hijab covering her hair. An emerald-green long evening dress with gold details and an emerald hijab, at an elegant evening party with warm bokeh lights, laughing. Medium shot. Vertical 9:16 photo, photorealistic, natural warm cinematic light, shallow depth of field. Keep the top 15% and bottom 20% of the frame free of faces and important detail. No text, no letters, no logos, no watermark, no children. Phone screens face away from the camera.
```

**`rana-special`**، المرجع: رنا

```
The same woman as in the reference photo, same face, hijab covering her hair. An elegant lilac long dress with a flowing cape and a lilac hijab, in a softly lit hall decorated with flowers for a special occasion, radiant smile. Medium shot. Vertical 9:16 photo, photorealistic, natural warm cinematic light, shallow depth of field. Keep the top 15% and bottom 20% of the frame free of faces and important detail. No text, no letters, no logos, no watermark, no children. Phone screens face away from the camera.
```

### ٦. المستشار والسوق (69–76 ث)

لا صور جديدة هنا. تظهر شاشات التطبيق فوق صورة `khaled-festive`.

### ٧. التوصيل (76–83 ث)

**`delivery-rana`**، المرجع: رنا والمندوب

```
The same woman and the same courier as in the reference photos, same faces (she: cream hijab, dusty-rose dress; he: plain dark-grey polo and cap). At the open front door of her home, the courier hands her a plain matte black box; both smile. Medium shot, the box in the centre. Vertical 9:16 photo, photorealistic, natural warm cinematic light, shallow depth of field. Keep the top 15% and bottom 20% of the frame free of faces and important detail. No text, no letters, no logos, no watermark, no children. Phone screens face away from the camera.
```

**`delivery-khaled`**، المرجع: خالد والمندوب

```
The same man and the same courier as in the reference photos, same faces (he: navy blazer, white shirt; courier: plain dark-grey polo and cap). At the open door of his apartment, the courier hands him a plain matte black box; both smile. Medium shot, the box in the centre. Vertical 9:16 photo, photorealistic, natural warm cinematic light, shallow depth of field. Keep the top 15% and bottom 20% of the frame free of faces and important detail. No text, no letters, no logos, no watermark, no children. Phone screens face away from the camera.
```

### ٨. «شكراً دولاب!» (83–85 ث)

**`thanks`**، المرجع: صورتا رنا وخالد معاً

```
The same woman and the same man as in the two reference photos, same faces and same outfits as at the café (she: cream hijab, dusty-rose dress; he: navy blazer, beige trousers). Standing side by side, each holding an opened plain black box, both laughing and cheering towards the camera, in a bright, warm living room. Medium-wide shot. Vertical 9:16 photo, photorealistic, natural warm cinematic light, shallow depth of field. Keep the top 15% and bottom 20% of the frame free of faces and important detail. No text, no letters, no logos, no watermark, no children. Phone screens face away from the camera.
```

---

## قائمة التسليم

أرسل 4 صور مرجعية و20 لقطة بهذه الأسماء:

`rana-ref`، `khaled-ref`، `lamees-ref`، `courier-ref`،
`rana-room`، `khaled-room`، `rana-call`، `lamees-call`، `rana-relief`، `rana-phone`، `khaled-phone`،
`cafe-wide`، `cafe-khaled`، `cafe-rana`،
`khaled-formal`، `khaled-traditional`، `khaled-festive`، `rana-formal`، `rana-traditional`، `rana-festive`، `rana-special`،
`delivery-rana`، `delivery-khaled`، `thanks`

إن لم تخرج لقطة جيدة بعد عدة محاولات، أرسل ما عندك. يملأ Claude مكانها بلقطة قريبة أو بشاشة التطبيق.

**ملاحظة للنشر:** راجع شروط Gemini للصور المولّدة قبل نشر الإعلان، وتأكد أن الصور الصادرة من حسابك تسمح بالاستخدام التجاري.
