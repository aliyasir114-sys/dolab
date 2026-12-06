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
  String get wardrobeSoon => get('wardrobeSoon');
  String get madeInSudan => get('madeInSudan');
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
  'wardrobeSoon': 'دولابك يصل في التحديث القادم من التطبيق.',
  'madeInSudan': 'سوداني الصنع',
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
  'wardrobeSoon': 'Your wardrobe comes with the next update of the app.',
  'madeInSudan': 'Made in Sudan',
  'tagline': 'Your wardrobe in your pocket, and your style starts with what you own.',
  'oneAccount': 'One account for the website and the app: your wardrobe is saved and in sync.',
};
