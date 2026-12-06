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

  String status(String code) => get('status.$code');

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
  'noMatch': 'لا قطع تطابق البحث.',
  'search': 'ابحث بالاسم أو النوع',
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
  'status.available': 'متاح',
  'status.laundry': 'في الغسيل',
  'status.repair': 'في الصيانة',
  'status.stored': 'مخزّن',
  'status.for_sale': 'للبيع',
  'status.donated': 'متبرَّع به',
  'status.lost': 'مفقود',
  'tagline': 'دولابك في جيبك… وأناقتك تبدأ مما تملك.',
  'oneAccount': 'حساب واحد للموقع والتطبيق — دولابك محفوظ ومتزامن دائماً.',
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
  'noMatch': 'No items match your search.',
  'search': 'Search by name or type',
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
  'status.available': 'Available',
  'status.laundry': 'In the laundry',
  'status.repair': 'Being repaired',
  'status.stored': 'Stored',
  'status.for_sale': 'For sale',
  'status.donated': 'Donated',
  'status.lost': 'Lost',
  'tagline': 'Your wardrobe in your pocket, and your style starts with what you own.',
  'oneAccount': 'One account for the website and the app: your wardrobe is saved and in sync.',
};
