import 'package:material_ui/material_ui.dart';

import '../api/api_client.dart';
import '../strings.dart';
import '../theme.dart';

const bodyShapes = ['rectangle', 'triangle', 'inverted_triangle', 'oval', 'hourglass'];
const faceShapes = ['oval', 'round', 'square', 'heart', 'long'];

/// My profile (design/Profile.dc.html; PROF-1). Decision 16: the measurements are read from the
/// server when this screen opens and live in this screen's memory only. They are never written to
/// the device (no database, no file, no preferences, no cache), never logged, and gone when the
/// screen closes. Every field is optional and can be deleted.
class ProfileScreen extends StatefulWidget {
  const ProfileScreen({super.key, required this.api, required this.newId});

  final ApiClient api;
  final String Function() newId;

  @override
  State<ProfileScreen> createState() => _ProfileScreenState();
}

class _ProfileScreenState extends State<ProfileScreen> {
  final _height = TextEditingController();
  final _weight = TextEditingController();
  final _size = TextEditingController();
  String? _body;
  String? _face;
  String? _version;
  String? _message;
  bool _busy = false;

  @override
  void initState() {
    super.initState();
    _load();
  }

  @override
  void dispose() {
    _height.dispose();
    _weight.dispose();
    _size.dispose();
    super.dispose();
  }

  static String _number(Object? value) {
    if (value == null) return '';
    final n = (value as num).toDouble();
    return n == n.roundToDouble() ? n.toInt().toString() : n.toString();
  }

  Future<void> _load() async {
    try {
      final p = await widget.api.send('GET', '/v1/me/profile') as Map<String, dynamic>;
      if (!mounted) return;
      setState(() {
        _height.text = _number(p['height_cm']);
        _weight.text = _number(p['weight_kg']);
        _size.text = (p['usual_size'] as String?) ?? '';
        _body = bodyShapes.contains(p['body_shape']) ? p['body_shape'] as String : null;
        _face = faceShapes.contains(p['face_shape']) ? p['face_shape'] as String : null;
        _version = p['version'] as String;
      });
    } on ApiError catch (error) {
      if (mounted) setState(() => _message = error.offline ? Strings.of(context).needsConnection : Strings.of(context).unexpected);
    }
  }

  Future<void> _run(Future<String?> Function(Strings s) action) async {
    final s = Strings.of(context);
    setState(() {
      _busy = true;
      _message = null;
    });
    String? message;
    try {
      message = await action(s);
    } on ApiError catch (error) {
      if (error.status == 409 && error.code == 'profile_deletion_pending') {
        message = s.deletionPending;
      } else if (error.status == 409) {
        await _load();
        message = s.changedElsewhere;
      } else {
        message = error.offline ? s.needsConnection : s.unexpected;
      }
    }
    if (!mounted) return;
    setState(() {
      _busy = false;
      _message = message;
    });
  }

  Future<void> _save() {
    final s = Strings.of(context);
    final height = _height.text.trim().isEmpty ? null : double.tryParse(_height.text.trim());
    final weight = _weight.text.trim().isEmpty ? null : double.tryParse(_weight.text.trim());
    if (_height.text.trim().isNotEmpty && (height == null || height < 50 || height > 260)) {
      setState(() => _message = s.heightRange);
      return Future.value();
    }
    if (_weight.text.trim().isNotEmpty && (weight == null || weight < 20 || weight > 400)) {
      setState(() => _message = s.weightRange);
      return Future.value();
    }
    return _run((s) async {
      final version = _version;
      if (version == null) return s.needsConnection;
      final answer = await widget.api.send('PUT', '/v1/me/profile', json: {
        'base_version': version,
        'height_cm': height,
        'weight_kg': weight,
        'usual_size': _size.text.trim().isEmpty ? null : _size.text.trim(),
        'body_shape': _body,
        'face_shape': _face,
      }) as Map<String, dynamic>;
      _version = answer['version'] as String;
      return s.profileSaved;
    });
  }

  Future<void> _clear() => _run((s) async {
        await widget.api.send('DELETE', '/v1/me/profile');
        await _load();
        return s.cleared;
      });

  @override
  Widget build(BuildContext context) {
    final s = Strings.of(context);
    Widget number(String key, TextEditingController c, String label, String hint) => Padding(
          padding: const EdgeInsets.only(bottom: DolabSpace.m),
          child: TextField(
            key: Key(key),
            controller: c,
            keyboardType: const TextInputType.numberWithOptions(decimal: true),
            textDirection: TextDirection.ltr,
            decoration: InputDecoration(labelText: label, helperText: hint),
          ),
        );
    Widget choice(String key, String label, String? value, List<String> codes, String Function(String) name,
            void Function(String?) set) =>
        Padding(
          padding: const EdgeInsets.only(bottom: DolabSpace.m),
          child: DropdownButtonFormField<String?>(
            key: Key(key),
            initialValue: value,
            decoration: InputDecoration(labelText: label),
            items: [
              DropdownMenuItem<String?>(value: null, child: Text(s.noChoice)),
              for (final code in codes) DropdownMenuItem<String?>(value: code, child: Text(name(code))),
            ],
            onChanged: (v) => setState(() => set(v)),
          ),
        );
    return Scaffold(
      appBar: AppBar(title: Text(s.profileTitle)),
      body: ListView(
        padding: const EdgeInsets.all(DolabSpace.m),
        children: [
          Text(s.profileIntro, style: const TextStyle(color: DolabColors.textSecondary)),
          const SizedBox(height: DolabSpace.s),
          Text(s.profileNote, key: const Key('profile-note')),
          const SizedBox(height: DolabSpace.l),
          if (_message != null)
            Padding(
              padding: const EdgeInsets.only(bottom: DolabSpace.m),
              child: Semantics(
                liveRegion: true,
                child: Text(_message!, key: const Key('profile-message'), style: const TextStyle(fontWeight: FontWeight.w600)),
              ),
            ),
          number('height', _height, s.height, s.heightRange),
          number('weight', _weight, s.weight, s.weightRange),
          Padding(
            padding: const EdgeInsets.only(bottom: DolabSpace.m),
            child: TextField(key: const Key('size'), controller: _size, decoration: InputDecoration(labelText: s.usualSize)),
          ),
          choice('body', s.bodyShape, _body, bodyShapes, s.bodyShapeName, (v) => _body = v),
          choice('face', s.faceShape, _face, faceShapes, s.faceShapeName, (v) => _face = v),
          FilledButton(key: const Key('save-profile'), onPressed: _busy ? null : _save, child: Text(s.saveMeasurements)),
          const SizedBox(height: DolabSpace.l),
          TextButton(
            key: const Key('clear-profile'),
            onPressed: _busy ? null : _clear,
            child: Text(s.clearProfile, style: const TextStyle(decoration: TextDecoration.underline)),
          ),
        ],
      ),
    );
  }
}
