import 'package:flutter/widgets.dart';

/// The app's words in Arabic and English, the same as the website's
/// (apps/web/lib/i18n/messages.ts). The display language is the device's own (decision 17).
class Strings {
  const Strings._(this._words, this.isArabic);

  final Map<String, String> _words;
  final bool isArabic;

  static Strings forLocale(Locale locale) =>
      locale.languageCode == 'ar' ? const Strings._(_ar, true) : const Strings._(_en, false);

  static Strings of(BuildContext context) => forLocale(Localizations.localeOf(context));

  String get(String key) => _words[key] ?? key;

  String get appName => get('appName');
  String get signInTitle => get('signInTitle');
  String get signUpTitle => get('signUpTitle');
  String get email => get('email');
  String get password => get('password');
  String get passwordHint => get('passwordHint');
  String get signIn => get('signIn');
  String get signUp => get('signUp');
  String get noAccount => get('noAccount');
  String get haveAccount => get('haveAccount');
  String get forgot => get('forgot');
  String get wrongCredentials => get('wrongCredentials');
  String get tooManyAttempts => get('tooManyAttempts');
  String get emailTaken => get('emailTaken');
  String get badEmail => get('badEmail');
  String get shortPassword => get('shortPassword');
  String get forgotTitle => get('forgotTitle');
  String get forgotIntro => get('forgotIntro');
  String get sendCode => get('sendCode');
  String get codeSent => get('codeSent');
  String get haveCode => get('haveCode');
  String get resetTitle => get('resetTitle');
  String get code => get('code');
  String get newPassword => get('newPassword');
  String get resetSubmit => get('resetSubmit');
  String get badCode => get('badCode');
  String get resetDone => get('resetDone');
  String get backToSignIn => get('backToSignIn');
  String get offline => get('offline');
  String get unexpected => get('unexpected');
  String get signOut => get('signOut');
  String get switchLanguage => get('switchLanguage');
  String get madeInSudan => get('madeInSudan');
  String get wardrobeTitle => get('wardrobeTitle');
  String get all => get('all');
  String get empty => get('empty');
  String get emptyFilter => get('emptyFilter');
  String get noMatch => get('noMatch');
  String get search => get('search');
  String get anyType => get('anyType');
  String get anyColour => get('anyColour');
  String get clearSearch => get('clearSearch');
  String get offlineCopy => get('offlineCopy');
  String get syncFailed => get('syncFailed');
  String get noPhoto => get('noPhoto');
  String get category => get('category');
  String get color => get('color');
  String get otherColors => get('otherColors');
  String get statusLabel => get('statusLabel');
  String get purchaseDate => get('purchaseDate');
  String get price => get('price');
  String get wearCount => get('wearCount');
  String get lastWorn => get('lastWorn');
  String get neverWorn => get('neverWorn');
  String get costPerWear => get('costPerWear');
  String get itemGone => get('itemGone');

  String get addItem => get('addItem');
  String get addTitle => get('addTitle');
  String get editTitle => get('editTitle');
  String get name => get('name');
  String get namePlaceholder => get('namePlaceholder');
  String get categoryPlaceholder => get('categoryPlaceholder');
  String get typeQuickPick => get('typeQuickPick');
  String useType(String type) => get('useType').replaceAll('{type}', type);
  String get colorPlaceholder => get('colorPlaceholder');
  String get dateHint => get('dateHint');
  String get currency => get('currency');
  String get currencyPlaceholder => get('currencyPlaceholder');
  String get optional => get('optional');
  String get save => get('save');
  String get saveChanges => get('saveChanges');
  String get cancel => get('cancel');
  String get required => get('required');
  String get tooLong => get('tooLong');
  String get badPrice => get('badPrice');
  String get badCurrency => get('badCurrency');
  String get currencyNeedsPrice => get('currencyNeedsPrice');
  String get futureDate => get('futureDate');
  String get badDate => get('badDate');
  String get saved => get('saved');
  String get edited => get('edited');
  String get replaced => get('replaced');
  String get reloaded => get('reloaded');
  String get conflict => get('conflict');
  String get needsConnection => get('needsConnection');
  String get passwordTitle => get('passwordTitle');
  String get currentPassword => get('currentPassword');
  String get changePassword => get('changePassword');
  String get passwordChanged => get('passwordChanged');
  String get wrongCurrent => get('wrongCurrent');
  String get wearToday => get('wearToday');
  String get wornToday => get('wornToday');
  String get undoWear => get('undoWear');
  String get wearUndone => get('wearUndone');
  String get cannotWear => get('cannotWear');
  String get changeStatus => get('changeStatus');
  String get statusChanged => get('statusChanged');
  String get statusLocked => get('statusLocked');
  String get edit => get('edit');
  String get deleteItem => get('deleteItem');
  String get deleteTitle => get('deleteTitle');
  String get deleteBody => get('deleteBody');
  String get deleteConfirm => get('deleteConfirm');
  String get addPhoto => get('addPhoto');
  String get camera => get('camera');
  String get gallery => get('gallery');
  String get photoAdded => get('photoAdded');
  String get photosFull => get('photosFull');
  String get photosListed => get('photosListed');
  String get photoRefused => get('photoRefused');
  String get deletePhoto => get('deletePhoto');
  String get deletePhotoBody => get('deletePhotoBody');
  String get photoDeleted => get('photoDeleted');

  String get account => get('account');
  String get settings => get('settings');
  String get accountLanguage => get('accountLanguage');
  String get accountLanguageHint => get('accountLanguageHint');
  String get arabic => get('arabic');
  String get english => get('english');
  String get timezone => get('timezone');
  String get timezoneHint => get('timezoneHint');
  String get accountCountry => get('accountCountry');
  String get accountCountryHint => get('accountCountryHint');
  String get badTimezone => get('badTimezone');
  String get saveSettings => get('saveSettings');
  String get settingsSaved => get('settingsSaved');
  String get settingsReplaced => get('settingsReplaced');
  String get profileTitle => get('profileTitle');
  String get profileIntro => get('profileIntro');
  String get profileNote => get('profileNote');
  String get height => get('height');
  String get weight => get('weight');
  String get heightRange => get('heightRange');
  String get weightRange => get('weightRange');
  String get usualSize => get('usualSize');
  String get bodyShape => get('bodyShape');
  String get faceShape => get('faceShape');
  String get noChoice => get('noChoice');
  String get saveMeasurements => get('saveMeasurements');
  String get profileSaved => get('profileSaved');
  String get changedElsewhere => get('changedElsewhere');
  String get deletionPending => get('deletionPending');
  String get clearProfile => get('clearProfile');
  String get clearProfileBody => get('clearProfileBody');
  String get cleared => get('cleared');
  String get privacy => get('privacy');
  String get exportHint => get('exportHint');
  String get exportButton => get('exportButton');
  String get exportBusy => get('exportBusy');
  String get deleteAccount => get('deleteAccount');
  String get deleteAccountTitle => get('deleteAccountTitle');
  String get deleteAccountBody => get('deleteAccountBody');
  String get deleteAccountConfirm => get('deleteAccountConfirm');
  String get deleteUnavailable => get('deleteUnavailable');

  String status(String code) => get('status.$code');
  String get itemPhoto => get('itemPhoto');
  String get itemPhotoHint => get('itemPhotoHint');
  String get photoReading => get('photoReading');
  String get photoReadFailed => get('photoReadFailed');
  String get suggestedColours => get('suggestedColours');
  String get unsureHint => get('unsureHint');
  String get removePhoto => get('removePhoto');
  String get savedPhotoFailed => get('savedPhotoFailed');
  String get savedOffline => get('savedOffline');
  String get savedOfflinePhoto => get('savedOfflinePhoto');
  String get editedOffline => get('editedOffline');
  String pendingCount(int n) => get('pendingCount').replaceAll('{n}', '$n');
  String get pendingTag => get('pendingTag');
  String get pendingItemNote => get('pendingItemNote');
  String get pendingEditNote => get('pendingEditNote');
  String dropped(String reason, String name) => get('dropped.$reason').replaceAll('{name}', name);
  String suggestedHint(String level) => get('suggestedHint').replaceAll('{level}', get('confidence.$level'));
  String useColour(String colour) => get('useColour').replaceAll('{colour}', colour);
  String quality(String code) => get('quality.$code');
  String bodyShapeName(String code) => get('body.$code');
  String faceShapeName(String code) => get('face.$code');

  String get unwornFilter => get('unwornFilter');
  String get unwornShow => get('unwornShow');
  String get unwornSetting => get('unwornSetting');
  String get unwornHint => get('unwornHint');
  String unwornNote(int items, int days) =>
      get('unwornNote').replaceAll('{items}', count(items)).replaceAll('{days}', daysCount(days));
  String emptyUnworn(int days) => get('emptyUnworn').replaceAll('{days}', daysCount(days));

  /// A period in days, with the Arabic number forms of the website; 0 turns the alert off.
  String daysCount(int n) {
    if (n == 0) return get('unwornOff');
    if (!isArabic) return n == 1 ? '1 day' : '$n days';
    if (n == 1) return 'يوم واحد';
    if (n == 2) return 'يومان';
    final rest = n % 100;
    if (rest >= 3 && rest <= 10) return '$n أيام';
    if (rest >= 11 && rest <= 99) return '$n يوماً';
    return '$n يوم';
  }

  /// "N items · M ready to wear", with the Arabic number forms of the website.
  String summary(int items, int available) =>
      get('summary').replaceAll('{items}', count(items)).replaceAll('{available}', '$available');

  String count(int n) {
    if (!isArabic) return n == 1 ? '1 item' : '$n items';
    if (n == 0) return 'لا قطع';
    if (n == 1) return 'قطعة واحدة';
    if (n == 2) return 'قطعتان';
    final rest = n % 100;
    if (rest >= 3 && rest <= 10) return '$n قطع';
    return '$n قطعة';
  }
  // The stylist (phase 3, part 3c), the same words as the website's `stylist` messages.
  String get stylist => get('stylist');
  String get stylistCaption => get('stylistCaption');
  String get stylistIntro => get('stylistIntro');
  String get occasion => get('occasion');
  String occasionName(String code) => get('occasion.$code');
  String outfitTitle(int n) => get('outfitTitle').replaceAll('{n}', '$n');
  String get outfitComplete => get('outfitComplete');
  String outfitMissing(List<String> pieces) =>
      get('outfitMissing').replaceAll('{pieces}', pieces.map((p) => get('piece.$p')).join(get('listJoin')));
  String get outfitWhy => get('outfitWhy');
  String reasonOccasion(String code) => get('reasonOccasion').replaceAll('{occasion}', get('occasionFor.$code'));
  String reasonOneColour(String colour) => get('reasonOneColour').replaceAll('{colour}', colour);
  String reasonSameColour(String colour) => get('reasonSameColour').replaceAll('{colour}', colour);
  String get reasonNeutrals => get('reasonNeutrals');
  String reasonNotWorn(String name, int days) =>
      get('reasonNotWorn').replaceAll('{name}', name).replaceAll('{days}', daysAgo(days));
  String get wearOutfit => get('wearOutfit');
  String get dismissOutfit => get('dismissOutfit');
  String get outfitWorn => get('outfitWorn');
  String get outfitDismissed => get('outfitDismissed');
  String get noOutfits => get('noOutfits');
  String leftOut(int n) => get('leftOut').replaceAll('{count}', '$n');

  /// A number of days after «منذ» / "for" (the website's `stylist.days`).
  String daysAgo(int n) {
    if (!isArabic) return n == 0 ? 'today' : (n == 1 ? '1 day' : '$n days');
    if (n == 0) return 'اليوم';
    if (n == 1) return 'يوم واحد';
    if (n == 2) return 'يومين';
    final rest = n % 100;
    if (rest >= 3 && rest <= 10) return '$n أيام';
    if (rest >= 11 && rest <= 99) return '$n يوماً';
    return '$n يوم';
  }

  // The market (phase 4, part 4c), the same words as the website's `market` messages.
  String market(String key) => get('market.$key');
  String heritage(String key) => get('heritage.$key');
  String heritageShown(int shown, int total) =>
      get('heritage.shown').replaceAll('{shown}', '$shown').replaceAll('{total}', '$total');
  String marketKind(String kind) => get('market.kind.$kind');
  String marketStep(String step) => get('market.step.$step');
  String marketReason(String reason) => get('market.reason').replaceAll('{reason}', reason);
  String marketItem(String name) => get('market.item').replaceAll('{name}', name);
  String marketReviewCount(int n) => get('market.reviewLink').replaceAll('{count}', '$n');
  // Phase 4d: conversations, orders, ratings and reports.
  String marketMessagesCount(int n) => get('market.messagesLink').replaceAll('{count}', '$n');
  String marketUnread(int n) => get('market.unread').replaceAll('{count}', '$n');
  String marketSellerRating(String stars, int count) =>
      get('market.sellerRating').replaceAll('{stars}', stars).replaceAll('{count}', '$count');
  String marketStarsOf(int n) => get('market.starsOf').replaceAll('{stars}', '$n');
  String marketYourRating(int n) => get('market.yourRating').replaceAll('{stars}', '$n');
  String marketOrderNote(String note) => get('market.orderNote').replaceAll('{note}', note);
  String marketReportOf(String reason) => get('market.reportOf').replaceAll('{reason}', reason);
  String tooLongMax(int max) => get('tooLong').replaceAll('{max}', '$max');
  String get tagline => get('tagline');
  String get oneAccount => get('oneAccount');
}

const _ar = <String, String>{
  'appName': 'دولاب',
  'signInTitle': 'تسجيل الدخول',
  'signUpTitle': 'حساب جديد',
  'email': 'البريد الإلكتروني',
  'password': 'كلمة المرور',
  'passwordHint': '8 أحرف على الأقل.',
  'signIn': 'دخول',
  'signUp': 'إنشاء الحساب',
  'noAccount': 'ليس لديك حساب؟',
  'haveAccount': 'لديك حساب؟',
  'forgot': 'نسيت كلمة المرور؟',
  'wrongCredentials': 'البريد أو كلمة المرور غير صحيحة.',
  'tooManyAttempts': 'محاولات كثيرة. انتظر قليلاً ثم حاول مجدداً.',
  'emailTaken': 'هذا البريد مسجّل. سجّل الدخول أو استعد كلمة المرور.',
  'badEmail': 'اكتب بريداً إلكترونياً صحيحاً.',
  'shortPassword': 'كلمة المرور 8 أحرف على الأقل.',
  'forgotTitle': 'استعادة كلمة المرور',
  'forgotIntro': 'اكتب بريدك وسنرسل إليه رمز الاستعادة.',
  'sendCode': 'أرسل الرمز',
  'codeSent': 'إن كان البريد مسجّلاً، فقد أُرسل إليه رمز صالح لمدة 30 دقيقة.',
  'haveCode': 'لديّ رمز',
  'resetTitle': 'كلمة مرور جديدة',
  'code': 'رمز الاستعادة',
  'newPassword': 'كلمة المرور الجديدة',
  'resetSubmit': 'احفظ كلمة المرور',
  'badCode': 'الرمز غير صحيح أو انتهت صلاحيته. اطلب رمزاً جديداً.',
  'resetDone': 'تغيّرت كلمة المرور. سجّل الدخول بها.',
  'backToSignIn': 'العودة إلى تسجيل الدخول',
  'offline': 'لا اتصال بالخادم. تحقق من الإنترنت ثم حاول مجدداً.',
  'unexpected': 'حدث خطأ غير متوقع. حاول مجدداً.',
  'signOut': 'تسجيل الخروج',
  'switchLanguage': 'English',
  'madeInSudan': 'سوداني الصنع',
  'wardrobeTitle': 'دولابي',
  'all': 'الكل',
  'summary': '{items} في الدولاب · {available} متاحة للارتداء',
  'empty': 'دولابك فارغ. أضف القطع من الموقع الآن، ومن التطبيق في التحديث القادم.',
  'emptyFilter': 'لا قطع بهذه الحالة.',
  'unwornFilter': 'لم تُلبس منذ مدة',
  'unwornShow': 'اعرضها',
  'unwornNote': '{items} متاحة لم تُلبس منذ {days} أو أكثر.',
  'emptyUnworn': 'لا قطع متاحة لم تُلبس منذ {days}. أحسنت.',
  'unwornSetting': 'تنبيه القطع غير المرتداة',
  'unwornHint': 'تظهر القطعة المتاحة في قائمة «لم تُلبس منذ مدة» إذا لم تلبسها طوال هذه المدة.',
  'unwornOff': 'أوقف التنبيه',
  'noMatch': 'لا قطع تطابق البحث.',
  'search': 'ابحث بالاسم أو النوع',
  'anyType': 'كل الأنواع',
  'anyColour': 'كل الألوان',
  'clearSearch': 'امسح البحث',
  'offlineCopy': 'لا اتصال: تعرض آخر نسخة محفوظة على جهازك.',
  'syncFailed': 'تعذّر تحديث الدولاب. اسحب للأسفل لتحاول مجدداً.',
  'noPhoto': 'لا صورة',
  'category': 'النوع',
  'color': 'اللون الأساسي',
  'otherColors': 'ألوان أخرى',
  'statusLabel': 'الحالة',
  'purchaseDate': 'تاريخ الشراء',
  'price': 'سعر الشراء',
  'wearCount': 'مرات الارتداء',
  'lastWorn': 'آخر ارتداء',
  'neverWorn': 'لم تُرتدَ بعد',
  'costPerWear': 'تكلفة الارتداء',
  'itemGone': 'لم تعد هذه القطعة في دولابك.',
  'itemPhoto': 'صورة القطعة',
  'itemPhotoHint': 'نقرأ منها ألوان القطعة، وتُحفظ معها.',
  'photoReading': 'نقرأ ألوان القطعة من الصورة…',
  'photoReadFailed': 'تعذّرت قراءة الصورة. اكتب اللون بنفسك.',
  'suggestedColours': 'ألوان من صورتك',
  'suggestedHint': 'اقترحنا اللون الأساسي من الصورة ({level}). إن لم يكن صحيحاً فاختر لوناً آخر أو اكتبه بنفسك.',
  'unsureHint': 'لم نتأكد من اللون. اختر لوناً أو اكتبه بنفسك.',
  'useColour': 'اجعل اللون الأساسي {colour}',
  'removePhoto': 'أزل الصورة',
  'savedPhotoFailed': 'حُفظت القطعة، لكن تعذّر رفع الصورة. أضفها من صفحة القطعة.',
  'savedOffline': 'حُفظت القطعة على هذا الجهاز، وستُرسل حين يعود الاتصال.',
  'savedOfflinePhoto': 'حُفظت القطعة على هذا الجهاز وستُرسل حين يعود الاتصال. الصورة تحتاج اتصالاً؛ أضفها من صفحة القطعة بعد ذلك.',
  'editedOffline': 'حُفظ التعديل على هذا الجهاز، وسيُرسل حين يعود الاتصال.',
  'pendingCount': 'قطع فيها تغييرات على هذا الجهاز لم تُرسل بعد: {n}',
  'pendingTag': 'لم يُرسل بعد',
  'pendingItemNote': 'هذه القطعة على هذا الجهاز فقط حتى يعود الاتصال. لبسها اليوم والصور تحتاج اتصالاً.',
  'pendingEditNote': 'في هذه القطعة تعديل لم يُرسل بعد، وسيُرسل حين يعود الاتصال.',
  'dropped.deleted': 'لم يُرسل تعديلك على «{name}»: حُذفت القطعة من جهاز آخر.',
  'dropped.newerElsewhere': 'لم يُرسل تعديلك على «{name}»: عُدّلت القطعة بعده من جهاز آخر، فبقي التعديل الأحدث.',
  'dropped.refused': 'لم يُقبل تعديلك على «{name}». راجع القطعة وأعده.',
  'confidence.high': 'ثقة عالية',
  'confidence.medium': 'ثقة متوسطة',
  'confidence.low': 'ثقة منخفضة',
  'quality.low_resolution': 'الصورة صغيرة، فالألوان أقل دقة.',
  'quality.too_dark': 'الصورة مظلمة، فقد يبدو اللون أغمق من حقيقته.',
  'quality.too_bright': 'الصورة شديدة الإضاءة، فقد يبدو اللون أفتح من حقيقته.',
  'quality.blurry': 'الصورة غير واضحة.',
  'quality.color_cast': 'يبدو أن على الصورة فلتراً أو إضاءة ملوّنة، فقد يختلف اللون عن حقيقته.',
  'quality.black_and_white': 'الصورة بالأبيض والأسود، فلا يُعرف اللون منها.',
  'quality.item_unclear': 'لم نميّز القطعة عن الخلفية. صوّرها على خلفية سادة بلون مختلف.',
  'status.available': 'متاح',
  'status.laundry': 'في الغسيل',
  'status.repair': 'في الصيانة',
  'status.stored': 'مخزّن',
  'status.for_sale': 'للبيع',
  'status.donated': 'متبرَّع به',
  'status.lost': 'مفقود',
  'status.sold': 'بيعت',
  'addItem': '+ إضافة قطعة',
  'addTitle': 'إضافة قطعة',
  'editTitle': 'تعديل البيانات',
  'name': 'اسم القطعة',
  'namePlaceholder': 'مثال: قميص كتان أسود',
  'categoryPlaceholder': 'مثال: قميص، جلابية، حذاء',
  'typeQuickPick': 'اختر النوع بلمسة',
  'useType': 'اجعل النوع {type}',
  'colorPlaceholder': 'مثال: أسود',
  'dateHint': 'YYYY-MM-DD',
  'currency': 'العملة',
  'currencyPlaceholder': 'مثال: \u2068SDG\u2069',
  'optional': '(اختياري)',
  'save': 'احفظ القطعة',
  'saveChanges': 'احفظ التعديلات',
  'cancel': 'إلغاء',
  'required': 'هذا الحقل مطلوب.',
  'tooLong': 'النص أطول من المسموح ({max} حرفاً).',
  'badPrice': 'اكتب رقماً، وحتى منزلتين عشريتين.',
  'badCurrency': 'رمز العملة 3 أحرف لاتينية، مثل SDG.',
  'currencyNeedsPrice': 'اكتب السعر مع العملة.',
  'futureDate': 'التاريخ في المستقبل.',
  'badDate': 'اكتب التاريخ بالصيغة YYYY-MM-DD.',
  'saved': 'حُفظت القطعة.',
  'edited': 'حُفظت التعديلات.',
  'replaced': 'حُفظ تعديلك. كان جهاز آخر قد غيّر بعض هذه البيانات قبلك، فحلّ تعديلك محلّه.',
  'reloaded': 'تغيّرت القطعة في مكان آخر، فعرضنا آخر نسخة منها. لم يُحفظ تعديلك؛ راجعها ثم أعده.',
  'conflict': 'تغيّرت القطعة أو لم يعد هذا الإجراء متاحاً.',
  'needsConnection': 'هذا يحتاج اتصالاً بالإنترنت. حاول حين يعود الاتصال.',
  'passwordTitle': 'تغيير كلمة المرور',
  'currentPassword': 'كلمة المرور الحالية',
  'changePassword': 'غيّر كلمة المرور',
  'passwordChanged': 'تغيّرت كلمة المرور، وخرجت أجهزتك الأخرى من الحساب.',
  'wrongCurrent': 'كلمة المرور الحالية غير صحيحة.',
  'wearToday': 'ارتديتها اليوم',
  'wornToday': 'سُجّل الارتداء لليوم.',
  'undoWear': 'تراجع',
  'wearUndone': 'أُلغي تسجيل الارتداء.',
  'cannotWear': 'تُرتدى القطع المتاحة فقط.',
  'changeStatus': 'غيّر الحالة إلى',
  'statusChanged': 'تغيّرت الحالة.',
  'statusLocked': 'لا تتغير حالة هذه القطعة من هنا.',
  'edit': 'تعديل البيانات',
  'deleteItem': 'احذف القطعة',
  'deleteTitle': 'حذف القطعة',
  'deleteBody': 'تُحذف القطعة وصورها وسجلها نهائياً، ولا يمكن التراجع.',
  'deleteConfirm': 'احذف نهائياً',
  'addPhoto': 'أضف صورة',
  'camera': 'الكاميرا',
  'gallery': 'المعرض',
  'photoAdded': 'أُضيفت الصورة.',
  'photosFull': '6 صور، وهو الحد الأقصى.',
  'photosListed': 'القطعة معروضة للبيع، وصورها تُراجع مع الإعلان. لإضافة صورة، اسحب الإعلان أولاً.',
  'photoRefused': 'لم تُقبل الصورة: JPEG أو PNG أو WebP، حتى 8 ميغابايت.',
  'deletePhoto': 'احذف هذه الصورة',
  'deletePhotoBody': 'تُحذف هذه الصورة نهائياً.',
  'photoDeleted': 'حُذفت الصورة.',
  'account': 'حسابي',
  'settings': 'الإعدادات',
  'accountLanguage': 'لغة الحساب',
  'accountLanguageHint': 'لغة الرسائل التي يرسلها دولاب إليك.',
  'arabic': 'العربية',
  'english': 'الإنجليزية',
  'timezone': 'المنطقة الزمنية',
  'timezoneHint': 'مثل Africa/Khartoum. تحدد «اليوم» في سجل الارتداء.',
  'badTimezone': 'اكتب منطقة زمنية صحيحة، مثل Africa/Khartoum.',
  'saveSettings': 'احفظ الإعدادات',
  'settingsSaved': 'حُفظت الإعدادات.',
  'settingsReplaced': 'حُفظت الإعدادات، وحلّت محلّ تغيير أُجري من جهاز آخر.',
  'profileTitle': 'ملفي الشخصي',
  'profileIntro': 'لملاءمة الاقتراحات والمقاسات',
  'profileNote': 'كل الحقول اختيارية. قياساتك لا يراها غيرك، ولا تُحفظ على هذا الجهاز.',
  'height': 'الطول (سم)',
  'weight': 'الوزن (كجم)',
  'heightRange': 'بين 50 و260 سم.',
  'weightRange': 'بين 20 و400 كجم.',
  'usualSize': 'مقاسي المعتاد',
  'bodyShape': 'شكل الجسم',
  'faceShape': 'شكل الوجه',
  'noChoice': 'دون تحديد',
  'body.rectangle': 'مستطيل',
  'body.triangle': 'مثلث',
  'body.inverted_triangle': 'مثلث مقلوب',
  'body.oval': 'بيضاوي',
  'body.hourglass': 'ساعة رملية',
  'face.oval': 'بيضاوي',
  'face.round': 'دائري',
  'face.square': 'مربع',
  'face.heart': 'قلب',
  'face.long': 'طويل',
  'saveMeasurements': 'احفظ القياسات',
  'profileSaved': 'تم الحفظ.',
  'changedElsewhere': 'تغيّر ملفك من مكان آخر، فعرضنا آخر ما حُفظ منه. راجعه ثم احفظ من جديد.',
  'deletionPending': 'يُستكمل حذف ملفك، حاول بعد قليل.',
  'clearProfile': 'احذف قياساتي',
  'clearProfileBody': 'تُحذف قياساتك وشكل الجسم والوجه. تبقى قطعك كما هي.',
  'cleared': 'حُذفت القياسات.',
  'privacy': 'الخصوصية',
  'exportHint': 'ملف JSON فيه كل ما يحفظه دولاب عنك، تختار أين تحفظه أو ترسله.',
  'exportButton': 'نزّل نسخة من بياناتي',
  'exportBusy': 'التصدير مشغول الآن. حاول بعد قليل.',
  'deleteAccount': 'احذف حسابي',
  'deleteAccountTitle': 'حذف الحساب',
  'deleteAccountBody': 'يُحذف حسابك وكل قطعك وصورك وسجلاتك نهائياً، ولا يمكن استعادتها. نزّل نسخة من بياناتك أولاً إن أردت.',
  'deleteAccountConfirm': 'احذف حسابي نهائياً',
  'deleteUnavailable': 'تعذّر الحذف الآن. لم يُحذف شيء؛ حاول بعد قليل.',
  'tagline': 'دولابك في جيبك… وأناقتك تبدأ مما تملك.',
  'oneAccount': 'حساب واحد للموقع والتطبيق — دولابك محفوظ ومتزامن دائماً.',
  'stylist': 'المستشار',
  'stylistCaption': 'ماذا ألبس اليوم؟',
  'stylistIntro': 'حتى ثلاث إطلالات من قطعك المتاحة، تتغير كل يوم.',
  'occasion': 'المناسبة',
  'occasion.daily': 'يومي',
  'occasion.work': 'عمل',
  'occasion.event': 'مناسبة',
  'occasion.travel': 'سفر',
  'occasionFor.daily': 'اليوم العادي',
  'occasionFor.work': 'العمل',
  'occasionFor.event': 'المناسبات',
  'occasionFor.travel': 'السفر',
  'outfitTitle': 'الإطلالة {n}',
  'outfitComplete': 'كاملة من دولابك',
  'outfitMissing': 'تنقصها: {pieces}',
  'piece.feet': 'حذاء',
  'piece.top': 'قطعة علوية',
  'piece.bottom': 'قطعة سفلية',
  'listJoin': '، ',
  'outfitWhy': 'لماذا اخترتها',
  'reasonOccasion': 'تناسب {occasion}.',
  'reasonOneColour': 'لون بارز واحد ({colour}) مع ألوان هادئة.',
  'reasonSameColour': 'لون {colour} يجمع القطع.',
  'reasonNeutrals': 'ألوان هادئة تتناسق معاً.',
  'reasonNotWorn': '«{name}» لم تُلبس منذ {days}.',
  'wearOutfit': 'سأرتديها اليوم',
  'dismissOutfit': 'ليست لي',
  'outfitWorn': 'سجّلتُ لبسها اليوم.',
  'outfitDismissed': 'لن تظهر لك هذه الإطلالة 30 يوماً.',
  'noOutfits': 'لا إطلالة لهذه المناسبة الآن. أضف قطعاً متاحة، أو جرّب مناسبة أخرى.',
  'leftOut': 'قطع بلا نوع من القائمة السريعة: {count}. اختر نوعها من صفحة القطعة ليستعملها المستشار.',
  'heritage.title': 'تراث العالم',
  'heritage.intro': 'اختر بلداً لتتعرف على أزيائه التقليدية ومناسباتها.',
  'heritage.search': 'ابحث عن بلد',
  'heritage.shown': '{shown} من {total}',
  'heritage.none': 'لا بلد بهذا الاسم بعد.',
  'heritage.more': 'تُضاف بلدان أخرى تباعاً.',
  'heritage.origin': 'الأصل',
  'heritage.occasions': 'المناسبات',
  'heritage.howToWear': 'طريقة الارتداء',
  'heritage.sources': 'المصادر',
  'heritage.offline': 'تحتاج اتصالاً لتحميل قسم التراث أول مرة.',
  'market.title': 'السوق',
  'market.caption': 'بِع واشترِ الملابس',
  'market.intro': 'ملابس وموضة فقط. لا يظهر إعلان قبل أن يراجعه فريق دولاب.',
  'market.closed': 'السوق لم يُفتح بعد.',
  'market.q': 'كلمة في العنوان',
  'market.kindLabel': 'الحال',
  'market.any': 'الكل',
  'market.find': 'ابحث',
  'market.none': 'لا إعلانات تطابق البحث.',
  'market.more': 'المزيد',
  'market.notFound': 'لم نجد هذا الإعلان. ربما سُحب.',
  'market.description': 'الوصف',
  'market.size': 'المقاس',
  'market.type': 'النوع',
  'market.colour': 'اللون',
  'market.price': 'السعر',
  'market.currency': 'العملة',
  'market.currencyHint': 'ثلاثة أحرف، مثل SSP أو USD.',
  'market.mine': 'إعلاناتي',
  'market.mineIntro': 'إعلاناتك في كل خطواتها.',
  'market.mineNone': 'لا إعلانات بعد. افتح قطعة من دولابك واخترها للبيع.',
  'market.stepLabel': 'الخطوة',
  'market.reason': 'السبب: {reason}',
  'market.confirm': 'أكّد وانشر',
  'market.confirmed': 'نُشر الإعلان في السوق.',
  'market.withdraw': 'اسحب الإعلان',
  'market.withdrawTitle': 'سحب الإعلان',
  'market.withdrawBody': 'يختفي الإعلان من السوق، وتعود القطعة إلى دولابك متاحة.',
  'market.withdrawn': 'سُحب الإعلان، وعادت القطعة متاحة.',
  'market.sell': 'اعرضها للبيع',
  'market.sellTitle': 'عرض قطعة للبيع',
  'market.sellIntro': 'يراجع فريق دولاب الإعلان، ثم تؤكده أنت فيُنشر. القطعة تصير «للبيع» حتى ينتهي الإعلان.',
  'market.item': 'القطعة: {name}',
  'market.listingTitle': 'عنوان الإعلان',
  'market.priceError': 'اكتب سعراً أكبر من صفر، بخانتين عشريتين على الأكثر.',
  'market.currencyError': 'اكتب رمز العملة بثلاثة أحرف.',
  'market.send': 'أرسل للمراجعة',
  'market.sent': 'أُرسل الإعلان للمراجعة.',
  'market.flaggedForSeller': 'نوع القطعة ليس من القائمة السريعة، فسيتأكد شخص من أنها ملابس أو أزياء قبل نشرها.',
  'market.otherType': 'أخرى',
  'market.notClothing': 'نوع القطعة ليس من القائمة السريعة، فلا يُعرف أنها ملابس. اختر نوعها من صفحة القطعة ثم أعد المحاولة.',
  'market.cannotSell': 'لا تُعرض للبيع إلا قطعة متاحة أو مخزّنة.',
  'market.onSale': 'معروضة للبيع. تابعها في إعلاناتي.',
  'market.review': 'المراجعة',
  'market.reviewIntro': 'إعلانات تنتظر مراجعة المحتوى، الأقدم أولاً. ما لم يجتز الفحص الآلي عليه علامة.',
  'market.reviewFlag': 'لم يجتز الفحص الآلي: نوعها «{type}» ليس من القائمة السريعة. تأكد أنها ملابس أو أزياء.',
  'market.reviewFlagNoType': 'لم يجتز الفحص الآلي: نوعها ليس من القائمة السريعة. تأكد أنها ملابس أو أزياء.',
  'market.reviewNone': 'لا إعلانات تنتظر المراجعة.',
  'market.reviewOnly': 'هذه الصفحة لمشرفي السوق فقط.',
  'market.approve': 'اقبل',
  'market.reject': 'ارفض',
  'market.rejectReason': 'سبب الرفض',
  'market.rejectReasonHint': 'يراه البائع.',
  'market.rejectReasonNeeded': 'اكتب سبب الرفض ليعرفه البائع.',
  'market.alreadyReviewed': 'راجع غيرك هذا الإعلان قبلك، فحدّثنا القائمة.',
  'market.reviewLink': 'المراجعة ({count})',
  'market.approved': 'قُبل الإعلان، وينتظر تأكيد البائع.',
  'market.rejected': 'رُفض الإعلان، وعادت القطعة إلى صاحبها متاحة.',
  'market.kind.new': 'جديد',
  'market.kind.used': 'مستعمل',
  'market.kind.heritage': 'تراثي',
  'market.step.uploaded': 'أُرسل',
  'market.step.auto_checked': 'ينتظر المراجعة',
  'market.step.content_reviewed': 'رُوجع، وينتظر تأكيدك',
  'market.step.seller_confirmed': 'أكّدتَه',
  'market.step.published': 'منشور في السوق',
  'market.step.rejected': 'مرفوض',
  'market.step.withdrawn': 'مسحوب',
  'market.step.reserved': 'محجوز لمشترٍ',
  'market.step.sold': 'بيعت',
  'market.step.removed': 'أزاله فريق دولاب',
  'market.sellerRating': 'تقييم البائع: {stars} من 5 ({count})',
  'market.noRatings': 'لم يُقيَّم البائع بعد.',
  'market.outside': 'الدفع والتسليم تتفقان عليهما بينكما خارج التطبيق.',
  'market.messages': 'الرسائل',
  'market.messagesLink': 'الرسائل ({count})',
  'market.messagesIntro': 'محادثاتك مع البائعين والمشترين. لا يظهر اسمك ولا اسم الطرف الآخر.',
  'market.messagesNone': 'لا محادثات بعد. افتح إعلاناً واكتب إلى بائعه.',
  'market.unread': 'غير مقروءة: {count}',
  'market.yourSide.buyer': 'تشتري',
  'market.yourSide.seller': 'تبيع',
  'market.otherSide.buyer': 'البائع',
  'market.otherSide.seller': 'المشتري',
  'market.you': 'أنت',
  'market.write': 'راسل البائع',
  'market.message': 'رسالتك',
  'market.messageHint': 'لا تكتب رقم هاتفك أو حسابك البنكي قبل أن تثق بالطرف الآخر.',
  'market.messageRequired': 'اكتب رسالة.',
  'market.sendMessage': 'أرسل',
  'market.messageSent': 'أُرسلت رسالتك. تابع المحادثة في الرسائل.',
  'market.openConversation': 'افتح المحادثة',
  'market.conversationClosed': 'انتهى الإعلان، فلا تُرسل رسائل جديدة.',
  'market.listingGone': 'الإعلان لم يعد في السوق.',
  'market.openListing': 'افتح الإعلان',
  'market.orders': 'الطلبات',
  'market.ordersIntro': 'طلبات الشراء التي أرسلتَها أو وصلتك.',
  'market.buying': 'أشتري',
  'market.selling': 'أبيع',
  'market.ordersNone': 'لا طلبات هنا بعد.',
  'market.orderState.requested': 'طلب جديد',
  'market.orderState.accepted': 'مقبول، ينتظر التسليم',
  'market.orderState.declined': 'مرفوض',
  'market.orderState.cancelled': 'ملغى',
  'market.orderState.completed': 'تم البيع',
  'market.cancelledByYou': 'ألغيتَه',
  'market.cancelledByOther.buyer': 'ألغاه البائع',
  'market.cancelledByOther.seller': 'ألغاه المشتري',
  'market.cancelledByMarket': 'أُلغي لأن فريق دولاب أزال الإعلان',
  'market.action.accept': 'اقبل الطلب',
  'market.action.decline': 'ارفض الطلب',
  'market.action.cancel': 'ألغِ الطلب',
  'market.action.complete': 'تم التسليم',
  'market.actionDone.accept': 'قبلتَ الطلب، وصار الإعلان محجوزاً لهذا المشتري.',
  'market.actionDone.decline': 'رفضتَ الطلب.',
  'market.actionDone.cancel': 'أُلغي الطلب.',
  'market.actionDone.complete': 'تم البيع، وصارت القطعة «بيعت» في دولابك.',
  'market.completeTitle': 'إتمام البيع',
  'market.completeBody': 'أكّد أنك سلّمت القطعة واستلمت ثمنها. ينتهي الإعلان، وتُرفض الطلبات الأخرى عليه، ولا يمكن التراجع.',
  'market.orderChanged': 'تغيّر الطلب قبل ذلك، فحُدّثت القائمة.',
  'market.orderNote': 'ملاحظة المشتري: {note}',
  'market.buy': 'اطلب الشراء',
  'market.buyIntro': 'يصل طلبك إلى البائع. إن قبله صار الإعلان محجوزاً لك.',
  'market.note': 'ملاحظة للبائع (اختيارية)',
  'market.ordered': 'أُرسل طلبك. تابعه في الطلبات.',
  'market.reservedNow': 'الإعلان محجوز لمشترٍ آخر الآن.',
  'market.alreadyOrdered': 'لديك طلب مفتوح على هذا الإعلان. تابعه في الطلبات.',
  'market.ownListing': 'هذا إعلانك.',
  'market.rate': 'قيّم البائع',
  'market.stars': 'عدد النجوم',
  'market.starsOf': '{stars} من 5',
  'market.starsNeeded': 'اختر عدد النجوم.',
  'market.comment': 'تعليق (اختياري)',
  'market.commentHint': 'لا يراه غيرك؛ يرى الناس متوسط النجوم فقط.',
  'market.saveRating': 'احفظ التقييم',
  'market.ratingSaved': 'حُفظ تقييمك.',
  'market.yourRating': 'تقييمك: {stars} من 5',
  'market.removeRating': 'احذف التقييم',
  'market.ratingRemoved': 'حُذف تقييمك.',
  'market.report': 'أبلغ عن الإعلان',
  'market.reportIntro': 'يراجع فريق دولاب البلاغ. لا يعرف البائع من أبلغ.',
  'market.reportReason': 'السبب',
  'market.reasonNeeded': 'اختر السبب.',
  'market.reasonOption.not_clothing': 'ليس ملابس أو موضة',
  'market.reasonOption.offensive': 'محتوى مسيء',
  'market.reasonOption.fraud': 'احتيال أو تضليل',
  'market.reasonOption.duplicate': 'إعلان مكرر',
  'market.reasonOption.other': 'سبب آخر',
  'market.reportDetails': 'تفاصيل (اختيارية)',
  'market.reportSend': 'أرسل البلاغ',
  'market.reported': 'وصل بلاغك، وسيراجعه فريق دولاب.',
  'market.alreadyReported': 'أبلغتَ عن هذا الإعلان من قبل.',
  'market.reports': 'البلاغات',
  'market.reportsIntro': 'بلاغات مفتوحة على إعلانات منشورة، الأقدم أولاً. لا يظهر من أبلغ.',
  'market.reportsNone': 'لا بلاغات مفتوحة.',
  'market.reportOf': 'البلاغ: {reason}',
  'market.dismiss': 'أبقِ الإعلان',
  'market.remove': 'أزل الإعلان',
  'market.removeReason': 'سبب الإزالة',
  'market.removeReasonHint': 'يراه البائع.',
  'market.removeReasonNeeded': 'اكتب السبب ليعرفه البائع.',
  'market.dismissed': 'أُغلق البلاغ، وبقي الإعلان.',
  'market.removed': 'أُزيل الإعلان، وأُلغيت طلباته المفتوحة.',
  'market.alreadyDecided': 'قرّر مراجع آخر في هذا البلاغ، فحُدّثت القائمة.',
  'market.tooMany': 'أرسلت كثيراً في وقت قصير. حاول بعد قليل.',
  'market.countryTitle': 'في أي بلد أنت؟',
  'market.countryIntro': 'لا تظهر إلا إعلانات بلدك، وتستطيع تغييره لاحقاً من حسابك.',
  'market.country': 'البلد',
  'market.countryPick': 'اختر بلدك.',
  'market.countrySave': 'احفظ البلد',
  'market.otherCountry': 'هذا الإعلان في بلد آخر، فلا تستطيع مراسلة بائعه أو طلبه.',
  'market.countryFirst': 'اختر بلدك أولاً من حسابك.',
  'accountCountry': 'بلدك',
  'accountCountryHint': 'للسوق: ترى إعلانات بلدك فقط.',
};

const _en = <String, String>{
  'appName': 'DOLAB',
  'signInTitle': 'Sign in',
  'signUpTitle': 'Create an account',
  'email': 'Email',
  'password': 'Password',
  'passwordHint': 'At least 8 characters.',
  'signIn': 'Sign in',
  'signUp': 'Create account',
  'noAccount': 'No account yet?',
  'haveAccount': 'Already have an account?',
  'forgot': 'Forgot your password?',
  'wrongCredentials': 'Wrong email or password.',
  'tooManyAttempts': 'Too many attempts. Wait a little, then try again.',
  'emailTaken': 'This email is already registered. Sign in or reset your password.',
  'badEmail': 'Enter a valid email address.',
  'shortPassword': 'The password needs at least 8 characters.',
  'forgotTitle': 'Reset your password',
  'forgotIntro': 'Enter your email and we will send you a reset code.',
  'sendCode': 'Send code',
  'codeSent': 'If this email is registered, a code valid for 30 minutes has been sent to it.',
  'haveCode': 'I have a code',
  'resetTitle': 'New password',
  'code': 'Reset code',
  'newPassword': 'New password',
  'resetSubmit': 'Save password',
  'badCode': 'The code is wrong or has expired. Ask for a new one.',
  'resetDone': 'Your password has changed. Sign in with it.',
  'backToSignIn': 'Back to sign in',
  'offline': 'Cannot reach the server. Check your connection, then try again.',
  'unexpected': 'Something went wrong. Try again.',
  'signOut': 'Sign out',
  'switchLanguage': 'العربية',
  'madeInSudan': 'Made in Sudan',
  'wardrobeTitle': 'My wardrobe',
  'all': 'All',
  'summary': '{items} in the wardrobe · {available} ready to wear',
  'empty': 'Your wardrobe is empty. Add items on the website now, and in the app with the next update.',
  'emptyFilter': 'No items with this status.',
  'unwornFilter': 'Not worn lately',
  'unwornShow': 'Show them',
  'unwornNote': '{items} available and not worn for {days} or more.',
  'emptyUnworn': 'No available item has gone {days} without being worn. Well done.',
  'unwornSetting': 'Unworn item alert',
  'unwornHint': 'Available items not worn for this long show under “Not worn lately”.',
  'unwornOff': 'Turn the alert off',
  'noMatch': 'No items match your search.',
  'search': 'Search by name or type',
  'anyType': 'All types',
  'anyColour': 'All colours',
  'clearSearch': 'Clear search',
  'offlineCopy': 'Offline: showing the copy saved on your device.',
  'syncFailed': 'The wardrobe could not be updated. Pull down to try again.',
  'noPhoto': 'No photo',
  'category': 'Type',
  'color': 'Main colour',
  'otherColors': 'Other colours',
  'statusLabel': 'Status',
  'purchaseDate': 'Purchase date',
  'price': 'Purchase price',
  'wearCount': 'Times worn',
  'lastWorn': 'Last worn',
  'neverWorn': 'Not worn yet',
  'costPerWear': 'Cost per wear',
  'itemGone': 'This item is no longer in your wardrobe.',
  'itemPhoto': 'Photo of the item',
  'itemPhotoHint': 'We read the item\'s colours from it, and save it with the item.',
  'photoReading': 'Reading the item\'s colours from the photo…',
  'photoReadFailed': 'Could not read the photo. Type the colour yourself.',
  'suggestedColours': 'Colours from your photo',
  'suggestedHint': 'We suggested the main colour from the photo ({level}). If it is wrong, pick another colour or type it.',
  'unsureHint': 'We are not sure of the colour. Pick one or type it.',
  'useColour': 'Make {colour} the main colour',
  'removePhoto': 'Remove the photo',
  'savedPhotoFailed': 'Item saved, but the photo could not be uploaded. Add it from the item\'s page.',
  'savedOffline': 'Item saved on this device. It will be sent when you are back online.',
  'savedOfflinePhoto': 'Item saved on this device and will be sent when you are back online. The photo needs a connection; add it from the item\'s page then.',
  'editedOffline': 'Change saved on this device. It will be sent when you are back online.',
  'pendingCount': 'Items with changes on this device not sent yet: {n}',
  'pendingTag': 'Not sent yet',
  'pendingItemNote': 'This item is only on this device until you are back online. Wearing it and photos need a connection.',
  'pendingEditNote': 'This item has a change not sent yet. It will be sent when you are back online.',
  'dropped.deleted': 'Your change to “{name}” was not sent: the item was deleted on another device.',
  'dropped.newerElsewhere': 'Your change to “{name}” was not sent: the item was changed later on another device, and the latest change stays.',
  'dropped.refused': 'Your change to “{name}” was not accepted. Check the item and try again.',
  'confidence.high': 'high confidence',
  'confidence.medium': 'medium confidence',
  'confidence.low': 'low confidence',
  'quality.low_resolution': 'The photo is small, so the colours are less accurate.',
  'quality.too_dark': 'The photo is dark, so the colour may look darker than it is.',
  'quality.too_bright': 'The photo is very bright, so the colour may look lighter than it is.',
  'quality.blurry': 'The photo is blurred.',
  'quality.color_cast': 'The photo seems to have a filter or coloured light, so the colour may differ from the real one.',
  'quality.black_and_white': 'The photo is black and white, so its colour cannot be read.',
  'quality.item_unclear': 'We could not tell the item from its background. Photograph it on a plain background of another colour.',
  'status.available': 'Available',
  'status.laundry': 'In the laundry',
  'status.repair': 'Being repaired',
  'status.stored': 'Stored',
  'status.for_sale': 'For sale',
  'status.donated': 'Donated',
  'status.lost': 'Lost',
  'status.sold': 'Sold',
  'addItem': '+ Add item',
  'addTitle': 'Add an item',
  'editTitle': 'Edit details',
  'name': 'Item name',
  'namePlaceholder': 'e.g. Black linen shirt',
  'categoryPlaceholder': 'e.g. Shirt, jalabiya, shoes',
  'typeQuickPick': 'Pick the type',
  'useType': 'Set the type to {type}',
  'colorPlaceholder': 'e.g. Black',
  'dateHint': 'YYYY-MM-DD',
  'currency': 'Currency',
  'currencyPlaceholder': 'e.g. SDG',
  'optional': '(optional)',
  'save': 'Save item',
  'saveChanges': 'Save changes',
  'cancel': 'Cancel',
  'required': 'This field is required.',
  'tooLong': 'Too long (at most {max} characters).',
  'badPrice': 'Enter a number with at most two decimals.',
  'badCurrency': 'A currency is 3 Latin letters, such as SDG.',
  'currencyNeedsPrice': 'Enter the price with the currency.',
  'futureDate': 'The date is in the future.',
  'badDate': 'Write the date as YYYY-MM-DD.',
  'saved': 'Item saved.',
  'edited': 'Changes saved.',
  'replaced': 'Saved. Another device had changed some of these details first; your change replaced it.',
  'reloaded': 'The item changed elsewhere, so its latest version is shown. Your change was not saved; check it and try again.',
  'conflict': 'The item has changed or this action is no longer allowed.',
  'needsConnection': 'This needs an internet connection. Try again when you are back online.',
  'passwordTitle': 'Change password',
  'currentPassword': 'Current password',
  'changePassword': 'Change password',
  'passwordChanged': 'Your password has changed, and your other devices have been signed out.',
  'wrongCurrent': 'The current password is wrong.',
  'wearToday': 'I wore it today',
  'wornToday': 'Today\'s wear is recorded.',
  'undoWear': 'Undo',
  'wearUndone': 'The wear was taken back.',
  'cannotWear': 'Only available items can be worn.',
  'changeStatus': 'Change status to',
  'statusChanged': 'Status changed.',
  'statusLocked': 'This item\'s status cannot be changed here.',
  'edit': 'Edit details',
  'deleteItem': 'Delete item',
  'deleteTitle': 'Delete the item',
  'deleteBody': 'The item, its photos and its history are deleted for good. This cannot be undone.',
  'deleteConfirm': 'Delete for good',
  'addPhoto': 'Add a photo',
  'camera': 'Camera',
  'gallery': 'Gallery',
  'photoAdded': 'Photo added.',
  'photosFull': '6 photos, the most an item can have.',
  'photosListed': 'This item is for sale, and its photos are reviewed with the listing. To add a photo, withdraw the listing first.',
  'photoRefused': 'The photo was refused: JPEG, PNG or WebP, up to 8 MB.',
  'deletePhoto': 'Delete this photo',
  'deletePhotoBody': 'This photo is deleted for good.',
  'photoDeleted': 'Photo deleted.',
  'account': 'My account',
  'settings': 'Settings',
  'accountLanguage': 'Account language',
  'accountLanguageHint': 'The language of the messages DOLAB sends you.',
  'arabic': 'Arabic',
  'english': 'English',
  'timezone': 'Time zone',
  'timezoneHint': 'Such as Africa/Khartoum. Sets what “today” means in your wear log.',
  'badTimezone': 'Enter a valid time zone, such as Africa/Khartoum.',
  'saveSettings': 'Save settings',
  'settingsSaved': 'Settings saved.',
  'settingsReplaced': 'Settings saved; they replaced a change made on another device.',
  'profileTitle': 'My profile',
  'profileIntro': 'For better-fitting suggestions and sizes',
  'profileNote': 'Every field is optional. Only you see your measurements, and they are not kept on this device.',
  'height': 'Height (cm)',
  'weight': 'Weight (kg)',
  'heightRange': 'Between 50 and 260 cm.',
  'weightRange': 'Between 20 and 400 kg.',
  'usualSize': 'My usual size',
  'bodyShape': 'Body shape',
  'faceShape': 'Face shape',
  'noChoice': 'Not set',
  'body.rectangle': 'Rectangle',
  'body.triangle': 'Triangle',
  'body.inverted_triangle': 'Inverted triangle',
  'body.oval': 'Oval',
  'body.hourglass': 'Hourglass',
  'face.oval': 'Oval',
  'face.round': 'Round',
  'face.square': 'Square',
  'face.heart': 'Heart',
  'face.long': 'Long',
  'saveMeasurements': 'Save measurements',
  'profileSaved': 'Saved.',
  'changedElsewhere': 'Your profile was changed elsewhere, so this shows what is saved now. Check it, then save again.',
  'deletionPending': 'Your profile deletion is being completed, try again shortly.',
  'clearProfile': 'Delete my measurements',
  'clearProfileBody': 'Your measurements and body and face shape are deleted. Your items stay as they are.',
  'cleared': 'Measurements deleted.',
  'privacy': 'Privacy',
  'exportHint': 'A JSON file with everything DOLAB keeps about you; you choose where to save or send it.',
  'exportButton': 'Download my data',
  'exportBusy': 'Exports are busy right now. Try again shortly.',
  'deleteAccount': 'Delete my account',
  'deleteAccountTitle': 'Delete account?',
  'deleteAccountBody': 'Your account and all your items, photos and records are deleted for good and cannot be recovered. Download a copy of your data first if you want one.',
  'deleteAccountConfirm': 'Delete my account for good',
  'deleteUnavailable': 'Deleting is not possible right now. Nothing was deleted; try again shortly.',
  'tagline': 'Your wardrobe in your pocket, and your style starts with what you own.',
  'oneAccount': 'One account for the website and the app: your wardrobe is saved and in sync.',
  'stylist': 'Stylist',
  'stylistCaption': 'What to wear today?',
  'stylistIntro': 'Up to three outfits from your available items, new each day.',
  'occasion': 'Occasion',
  'occasion.daily': 'Daily',
  'occasion.work': 'Work',
  'occasion.event': 'Event',
  'occasion.travel': 'Travel',
  'occasionFor.daily': 'an ordinary day',
  'occasionFor.work': 'work',
  'occasionFor.event': 'events',
  'occasionFor.travel': 'travel',
  'outfitTitle': 'Outfit {n}',
  'outfitComplete': 'Complete from your wardrobe',
  'outfitMissing': 'Needs: {pieces}',
  'piece.feet': 'shoes',
  'piece.top': 'a top',
  'piece.bottom': 'a bottom',
  'listJoin': ', ',
  'outfitWhy': 'Why this outfit',
  'reasonOccasion': 'Suits {occasion}.',
  'reasonOneColour': 'One strong colour ({colour}) with calm colours.',
  'reasonSameColour': '{colour} ties the pieces together.',
  'reasonNeutrals': 'Calm colours that go together.',
  'reasonNotWorn': '“{name}” has not been worn for {days}.',
  'wearOutfit': "I'll wear it today",
  'dismissOutfit': 'Not for me',
  'outfitWorn': 'Recorded as worn today.',
  'outfitDismissed': "You won't see this outfit for 30 days.",
  'noOutfits': 'No outfit for this occasion right now. Add available items, or try another occasion.',
  'leftOut': "Items without a type from the quick list: {count}. Pick one on the item's page so the stylist can use them.",
  'heritage.title': 'World heritage',
  'heritage.intro': 'Choose a country to learn about its traditional dress and when it is worn.',
  'heritage.search': 'Search for a country',
  'heritage.shown': '{shown} of {total}',
  'heritage.none': 'No country by that name yet.',
  'heritage.more': 'More countries are added over time.',
  'heritage.origin': 'Origin',
  'heritage.occasions': 'Occasions',
  'heritage.howToWear': 'How it is worn',
  'heritage.sources': 'Sources',
  'heritage.offline': 'The heritage section needs a connection the first time it loads.',
  'market.title': 'Market',
  'market.caption': 'Buy and sell clothes',
  'market.intro': 'Clothing and fashion only. No listing shows before the DOLAB team reviews it.',
  'market.closed': 'The market is not open yet.',
  'market.q': 'A word in the title',
  'market.kindLabel': 'Condition',
  'market.any': 'Any',
  'market.find': 'Search',
  'market.none': 'No listings match the search.',
  'market.more': 'More',
  'market.notFound': 'We could not find this listing. It may have been withdrawn.',
  'market.description': 'Description',
  'market.size': 'Size',
  'market.type': 'Type',
  'market.colour': 'Colour',
  'market.price': 'Price',
  'market.currency': 'Currency',
  'market.currencyHint': 'Three letters, like SSP or USD.',
  'market.mine': 'My listings',
  'market.mineIntro': 'Your listings at every step.',
  'market.mineNone': 'No listings yet. Open an item in your wardrobe and put it up for sale.',
  'market.stepLabel': 'Step',
  'market.reason': 'Reason: {reason}',
  'market.confirm': 'Confirm and publish',
  'market.confirmed': 'The listing is published in the market.',
  'market.withdraw': 'Withdraw the listing',
  'market.withdrawTitle': 'Withdraw the listing',
  'market.withdrawBody': 'The listing leaves the market, and the item is back in your wardrobe as available.',
  'market.withdrawn': 'The listing is withdrawn, and the item is available again.',
  'market.sell': 'Put it up for sale',
  'market.sellTitle': 'Put an item up for sale',
  'market.sellIntro': 'The DOLAB team reviews the listing, then you confirm it and it is published. The item is for sale until the listing ends.',
  'market.item': 'Item: {name}',
  'market.listingTitle': 'Listing title',
  'market.priceError': 'Write a price above zero, with at most two decimals.',
  'market.currencyError': 'Write the currency\'s three-letter code.',
  'market.send': 'Send for review',
  'market.sent': 'The listing is sent for review.',
  'market.flaggedForSeller': 'The item\'s type is not on the quick list, so a person will check that it is clothing or fashion before it is published.',
  'market.otherType': 'Other',
  'market.notClothing': 'The item\'s type is not on the quick list, so it cannot be told to be clothing. Pick its type on the item\'s page and try again.',
  'market.cannotSell': 'Only an available or stored item can be put up for sale.',
  'market.onSale': 'For sale. Follow it in My listings.',
  'market.review': 'Review',
  'market.reviewIntro': 'Listings waiting for a content review, oldest first. Those the automatic check could not pass are marked.',
  'market.reviewFlag': 'Not passed by the automatic check: its type, "{type}", is not on the quick list. Check that it is clothing or fashion.',
  'market.reviewFlagNoType': 'Not passed by the automatic check: its type is not on the quick list. Check that it is clothing or fashion.',
  'market.reviewNone': 'No listings are waiting for review.',
  'market.reviewOnly': 'This page is for market reviewers only.',
  'market.approve': 'Approve',
  'market.reject': 'Reject',
  'market.rejectReason': 'Reason for rejecting',
  'market.rejectReasonHint': 'The seller sees it.',
  'market.rejectReasonNeeded': 'Write why, so the seller knows.',
  'market.alreadyReviewed': 'Someone else reviewed this listing first, so the list was refreshed.',
  'market.reviewLink': 'Review ({count})',
  'market.approved': 'Approved; it waits for the seller to confirm.',
  'market.rejected': 'Rejected; the item is back with its owner as available.',
  'market.kind.new': 'New',
  'market.kind.used': 'Used',
  'market.kind.heritage': 'Heritage',
  'market.step.uploaded': 'Sent',
  'market.step.auto_checked': 'Waiting for review',
  'market.step.content_reviewed': 'Reviewed, waiting for you to confirm',
  'market.step.seller_confirmed': 'Confirmed by you',
  'market.step.published': 'Published in the market',
  'market.step.rejected': 'Rejected',
  'market.step.withdrawn': 'Withdrawn',
  'market.step.reserved': 'Reserved for a buyer',
  'market.step.sold': 'Sold',
  'market.step.removed': 'Removed by the DOLAB team',
  'market.sellerRating': 'Seller rating: {stars} of 5 ({count})',
  'market.noRatings': 'The seller has no ratings yet.',
  'market.outside': 'You agree on payment and handover between you, outside the app.',
  'market.messages': 'Messages',
  'market.messagesLink': 'Messages ({count})',
  'market.messagesIntro': 'Your conversations with buyers and sellers. Names are not shown.',
  'market.messagesNone': 'No conversations yet. Open a listing and write to its seller.',
  'market.unread': 'Unread: {count}',
  'market.yourSide.buyer': 'Buying',
  'market.yourSide.seller': 'Selling',
  'market.otherSide.buyer': 'The seller',
  'market.otherSide.seller': 'The buyer',
  'market.you': 'You',
  'market.write': 'Message the seller',
  'market.message': 'Your message',
  'market.messageHint': 'Do not share your phone number or bank account until you trust the other side.',
  'market.messageRequired': 'Write a message.',
  'market.sendMessage': 'Send',
  'market.messageSent': 'Your message is sent. Follow the conversation in Messages.',
  'market.openConversation': 'Open the conversation',
  'market.conversationClosed': 'The listing has ended, so no new messages can be sent.',
  'market.listingGone': 'The listing is no longer in the market.',
  'market.openListing': 'Open the listing',
  'market.orders': 'Orders',
  'market.ordersIntro': 'The orders you sent or received.',
  'market.buying': 'Buying',
  'market.selling': 'Selling',
  'market.ordersNone': 'No orders here yet.',
  'market.orderState.requested': 'New request',
  'market.orderState.accepted': 'Accepted, waiting for handover',
  'market.orderState.declined': 'Declined',
  'market.orderState.cancelled': 'Cancelled',
  'market.orderState.completed': 'Sold',
  'market.cancelledByYou': 'Cancelled by you',
  'market.cancelledByOther.buyer': 'Cancelled by the seller',
  'market.cancelledByOther.seller': 'Cancelled by the buyer',
  'market.cancelledByMarket': 'Cancelled because the DOLAB team removed the listing',
  'market.action.accept': 'Accept',
  'market.action.decline': 'Decline',
  'market.action.cancel': 'Cancel the order',
  'market.action.complete': 'Handed over',
  'market.actionDone.accept': 'You accepted the order, and the listing is reserved for this buyer.',
  'market.actionDone.decline': 'You declined the order.',
  'market.actionDone.cancel': 'The order is cancelled.',
  'market.actionDone.complete': 'Sold. The item is marked «Sold» in your wardrobe.',
  'market.completeTitle': 'Complete the sale',
  'market.completeBody': 'Confirm that you handed the item over and were paid. The listing ends, other orders on it are declined, and this cannot be undone.',
  'market.orderChanged': 'The order changed before that, so the list was refreshed.',
  'market.orderNote': "Buyer's note: {note}",
  'market.buy': 'Ask to buy',
  'market.buyIntro': 'Your order goes to the seller. If they accept it, the listing is reserved for you.',
  'market.note': 'Note for the seller (optional)',
  'market.ordered': 'Your order is sent. Follow it in Orders.',
  'market.reservedNow': 'The listing is reserved for another buyer right now.',
  'market.alreadyOrdered': 'You have an open order on this listing. Follow it in Orders.',
  'market.ownListing': 'This is your listing.',
  'market.rate': 'Rate the seller',
  'market.stars': 'Stars',
  'market.starsOf': '{stars} of 5',
  'market.starsNeeded': 'Choose how many stars.',
  'market.comment': 'Comment (optional)',
  'market.commentHint': 'Only you see it; others see the average stars only.',
  'market.saveRating': 'Save the rating',
  'market.ratingSaved': 'Your rating is saved.',
  'market.yourRating': 'Your rating: {stars} of 5',
  'market.removeRating': 'Delete the rating',
  'market.ratingRemoved': 'Your rating is deleted.',
  'market.report': 'Report the listing',
  'market.reportIntro': 'The DOLAB team reviews the report. The seller does not learn who reported it.',
  'market.reportReason': 'Reason',
  'market.reasonNeeded': 'Choose a reason.',
  'market.reasonOption.not_clothing': 'Not clothing or fashion',
  'market.reasonOption.offensive': 'Offensive content',
  'market.reasonOption.fraud': 'Fraud or misleading',
  'market.reasonOption.duplicate': 'Duplicate listing',
  'market.reasonOption.other': 'Something else',
  'market.reportDetails': 'Details (optional)',
  'market.reportSend': 'Send the report',
  'market.reported': 'Your report arrived, and the DOLAB team will review it.',
  'market.alreadyReported': 'You already reported this listing.',
  'market.reports': 'Reports',
  'market.reportsIntro': 'Open reports on published listings, oldest first. Who reported is not shown.',
  'market.reportsNone': 'No open reports.',
  'market.reportOf': 'Report: {reason}',
  'market.dismiss': 'Keep the listing',
  'market.remove': 'Remove the listing',
  'market.removeReason': 'Reason for removing',
  'market.removeReasonHint': 'The seller sees it.',
  'market.removeReasonNeeded': 'Write why, so the seller knows.',
  'market.dismissed': 'The report is closed, and the listing stays.',
  'market.removed': 'The listing is removed, and its open orders are cancelled.',
  'market.alreadyDecided': 'Another reviewer decided on this report first, so the list was refreshed.',
  'market.tooMany': 'You sent a lot in a short time. Try again in a little while.',
  'market.countryTitle': 'Which country are you in?',
  'market.countryIntro': 'Only listings in your country show. You can change it in your account.',
  'market.country': 'Country',
  'market.countryPick': 'Choose your country.',
  'market.countrySave': 'Save the country',
  'market.otherCountry': 'This listing is in another country, so you cannot message or order it.',
  'market.countryFirst': 'Choose your country first, in your account.',
  'accountCountry': 'Your country',
  'accountCountryHint': 'For the market: you see only listings in your country.',
};
