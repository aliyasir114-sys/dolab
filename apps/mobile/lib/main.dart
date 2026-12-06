import 'package:material_ui/material_ui.dart';

import 'api/api_client.dart';
import 'app.dart';
import 'auth/session.dart';
import 'auth/token_store.dart';

/// The server's address, given when the app is built:
///   flutter build apk --dart-define=DOLAB_API_URL=https://api.example
/// There is no default: a build without it says so instead of calling a guessed server.
const apiUrl = String.fromEnvironment('DOLAB_API_URL');

void main() {
  WidgetsFlutterBinding.ensureInitialized();
  if (apiUrl.isEmpty) {
    runApp(const MaterialApp(home: Scaffold(body: Center(child: Text('DOLAB_API_URL is not set in this build')))));
    return;
  }
  final session = Session(ApiClient(baseUrl: Uri.parse(apiUrl), tokens: SecureTokenStore()));
  runApp(DolabApp(session: session));
  session.restore();
}
