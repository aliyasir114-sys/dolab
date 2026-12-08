import 'package:material_ui/material_ui.dart';
import 'package:path/path.dart' as p;
import 'package:sqflite/sqflite.dart';

import 'account/file_sharer.dart';
import 'api/api_client.dart';
import 'app.dart';
import 'auth/session.dart';
import 'auth/token_store.dart';
import 'local/sqlite_store.dart';
import 'items/photo_source.dart';
import 'services.dart';

/// The server's address, given when the app is built:
///   flutter build apk --dart-define=DOLAB_API_URL=https://api.example
/// There is no default: a build without it says so instead of calling a guessed server.
const apiUrl = String.fromEnvironment('DOLAB_API_URL');

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  if (apiUrl.isEmpty) {
    runApp(const MaterialApp(home: Scaffold(body: Center(child: Text('DOLAB_API_URL is not set in this build')))));
    return;
  }
  final store = await SqliteWardrobeStore.open(databaseFactory, p.join(await getDatabasesPath(), 'dolab.db'));
  final api = ApiClient(baseUrl: Uri.parse(apiUrl), tokens: SecureTokenStore());
  final session = Session(api, onEnd: store.clear);
  runApp(DolabApp(session: session, services: Services(api: api, store: store, photos: DevicePhotoSource(), files: SystemFileSharer())));
  await session.restore();
}
