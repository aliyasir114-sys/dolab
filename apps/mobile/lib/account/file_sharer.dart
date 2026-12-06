import 'dart:typed_data';

import 'package:share_plus/share_plus.dart';

/// Hands a file to the system's share sheet, where the person chooses where it goes (Files,
/// Drive, email...). Replaced by a fake in tests.
abstract class FileSharer {
  Future<void> share(List<int> bytes, String filename, String mimeType);
}

class SystemFileSharer implements FileSharer {
  @override
  Future<void> share(List<int> bytes, String filename, String mimeType) async {
    await SharePlus.instance.share(ShareParams(
      files: [XFile.fromData(Uint8List.fromList(bytes), mimeType: mimeType)],
      fileNameOverrides: [filename],
    ));
  }
}
