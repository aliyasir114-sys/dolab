import '../api/api_client.dart';
import '../strings.dart';

/// What to tell the person about a failed account request.
String accountError(Strings s, Object error) {
  if (error is! ApiError) return s.unexpected;
  if (error.offline) return s.offline;
  switch (error.status) {
    case 401:
      return s.wrongCredentials;
    case 409:
      return s.emailTaken;
    case 429:
      return s.tooManyAttempts;
    case 400:
      return s.badCode;
    case 422:
      return s.badEmail;
    default:
      return s.unexpected;
  }
}
