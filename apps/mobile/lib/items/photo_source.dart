import 'package:image_picker/image_picker.dart';

enum PhotoFrom { camera, gallery }

class PickedPhoto {
  const PickedPhoto(this.bytes, this.filename, this.contentType);

  final List<int> bytes;
  final String filename;
  final String contentType;
}

/// Where a new photo comes from: the camera or the gallery, one photo the person chooses (W5:
/// no access to the whole gallery). Replaced by a fake in tests.
abstract class PhotoSource {
  Future<PickedPhoto?> pick(PhotoFrom from);
}

class DevicePhotoSource implements PhotoSource {
  DevicePhotoSource([ImagePicker? picker]) : _picker = picker ?? ImagePicker();

  final ImagePicker _picker;

  @override
  Future<PickedPhoto?> pick(PhotoFrom from) async {
    final file = await _picker.pickImage(
      source: from == PhotoFrom.camera ? ImageSource.camera : ImageSource.gallery,
      // Kept under the server's 8 MB, and quick to send on a slow connection.
      maxWidth: 2048,
      maxHeight: 2048,
      imageQuality: 85,
    );
    if (file == null) return null;
    final bytes = await file.readAsBytes();
    return PickedPhoto(bytes, file.name, file.mimeType ?? contentTypeOf(file.name));
  }
}

String contentTypeOf(String filename) {
  final name = filename.toLowerCase();
  if (name.endsWith('.png')) return 'image/png';
  if (name.endsWith('.webp')) return 'image/webp';
  return 'image/jpeg';
}
