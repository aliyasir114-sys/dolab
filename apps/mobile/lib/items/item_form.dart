import 'dart:typed_data';

import 'package:dolab_api/dolab_api.dart';
import 'package:material_ui/material_ui.dart';

import '../api/api_client.dart';
import '../services.dart';
import '../strings.dart';
import '../theme.dart';
import 'colour_suggestion.dart';
import 'item_types.dart';
import 'item_writer.dart';
import 'photo_source.dart';

/// Statuses an item may be created with (services/api/app/transitions.py, CREATABLE).
const creatable = ['available', 'laundry', 'repair', 'stored', 'lost'];

/// What the person typed, checked as the website checks it. Returns the API fields, or the
/// first problem to show.
({Map<String, Object?>? fields, String? problem}) readForm(
  Strings s, {
  required String name,
  required String category,
  required String color,
  required String date,
  required String price,
  required String currency,
  DateTime? today,
}) {
  String? tooLong(String value, int max) => value.length > max ? s.tooLong.replaceAll('{max}', '$max') : null;
  final n = name.trim(), c = category.trim(), col = color.trim(), d = date.trim(), p = price.trim();
  final cur = currency.trim().toUpperCase();
  if (n.isEmpty || c.isEmpty) return (fields: null, problem: s.required);
  final long = tooLong(n, 120) ?? tooLong(c, 60) ?? tooLong(col, 40);
  if (long != null) return (fields: null, problem: long);
  if (p.isNotEmpty && !RegExp(r'^\d{1,10}(\.\d{1,2})?$').hasMatch(p)) return (fields: null, problem: s.badPrice);
  if (cur.isNotEmpty && !RegExp(r'^[A-Z]{3}$').hasMatch(cur)) return (fields: null, problem: s.badCurrency);
  if (cur.isNotEmpty && p.isEmpty) return (fields: null, problem: s.currencyNeedsPrice);
  if (d.isNotEmpty) {
    final parsed = RegExp(r'^\d{4}-\d{2}-\d{2}$').hasMatch(d) ? DateTime.tryParse(d) : null;
    if (parsed == null || _formatDate(parsed) != d) return (fields: null, problem: s.badDate);
    final now = today ?? DateTime.now();
    if (parsed.isAfter(DateTime(now.year, now.month, now.day))) return (fields: null, problem: s.futureDate);
  }
  return (
    fields: {
      'name': n,
      'category': c,
      'primary_color': col.isEmpty ? null : col,
      'purchase_date': d.isEmpty ? null : d,
      'purchase_price': p.isEmpty ? null : p,
      'currency': cur.isEmpty ? null : cur,
    },
    problem: null,
  );
}

String _formatDate(DateTime d) =>
    '${d.year.toString().padLeft(4, '0')}-${d.month.toString().padLeft(2, '0')}-${d.day.toString().padLeft(2, '0')}';

/// Add an item, or edit one (design/Item.dc.html). Needs a connection.
class ItemFormScreen extends StatefulWidget {
  const ItemFormScreen({super.key, required this.services, this.item});

  final Services services;

  /// The item to edit; null to add one.
  final ItemOut? item;

  @override
  State<ItemFormScreen> createState() => _ItemFormScreenState();
}

class _ItemFormScreenState extends State<ItemFormScreen> {
  late final _name = TextEditingController(text: widget.item?.name ?? '');
  late final _category = TextEditingController(text: widget.item?.category ?? '');
  late final _color = TextEditingController(text: widget.item?.primaryColor ?? '');
  late final _date = TextEditingController(text: widget.item?.purchaseDate ?? '');
  late final _price = TextEditingController(text: widget.item?.purchasePrice ?? '');
  late final _currency = TextEditingController(text: widget.item?.currency ?? '');
  String _status = 'available';
  String? _message;
  bool _busy = false;

  // The photo chosen while adding (phase 2): its colours are read at once, as a suggestion the
  // person keeps or corrects, and it is saved with the item.
  PickedPhoto? _photo;
  PhotoAnalysisOut? _analysis;
  bool _reading = false;
  bool _readFailed = false;
  int _readCount = 0; // only the newest reading counts when the photo changes quickly
  String _filledColour = ''; // the colour a reading put in the field, which a newer reading may replace

  static final _outlined = OutlinedButton.styleFrom(
    foregroundColor: DolabColors.textMain,
    side: const BorderSide(color: DolabColors.primary),
    shape: const RoundedRectangleBorder(),
    minimumSize: const Size(44, 44),
  );

  @override
  void initState() {
    super.initState();
    // The colour chips show which colour the field holds, typed or picked.
    _color.addListener(_colourChanged);
    // The type chips show which type the field holds, typed or picked.
    _category.addListener(_typeChanged);
  }

  void _typeChanged() {
    if (mounted) setState(() {});
  }

  void _colourChanged() {
    if (mounted && _analysis != null) setState(() {});
  }

  @override
  void dispose() {
    for (final c in [_name, _category, _color, _date, _price, _currency]) {
      c.dispose();
    }
    super.dispose();
  }

  Future<void> _choosePhoto(PhotoFrom from) async {
    final picked = await widget.services.photos.pick(from);
    if (picked == null || !mounted) return;
    final mine = ++_readCount;
    setState(() {
      _photo = picked;
      _analysis = null;
      _reading = true;
      _readFailed = false;
    });
    final arabic = Strings.of(context).isArabic;
    try {
      final analysis = await widget.services.writer.analyze(picked.bytes, picked.filename, picked.contentType);
      if (!mounted || mine != _readCount) return;
      setState(() {
        _analysis = analysis;
        _reading = false;
        final colour = colourToFill(analysis, arabic: arabic);
        // Never over what the person typed: only an empty field, or one a reading filled before.
        final typed = _color.text.trim();
        if (colour != null && (typed.isEmpty || _color.text == _filledColour)) {
          _filledColour = colour;
          _color.text = colour;
        }
      });
    } on ApiError {
      if (!mounted || mine != _readCount) return;
      setState(() {
        _reading = false;
        _readFailed = true;
      });
    }
  }

  void _removePhoto() {
    setState(() {
      _readCount++;
      _photo = null;
      _analysis = null;
      _reading = false;
      _readFailed = false;
    });
  }

  Future<void> _save() async {
    final s = Strings.of(context);
    final read = readForm(s, name: _name.text, category: _category.text, color: _color.text, date: _date.text,
        price: _price.text, currency: _currency.text);
    if (read.fields == null) {
      setState(() => _message = read.problem);
      return;
    }
    setState(() {
      _busy = true;
      _message = null;
    });
    final writer = widget.services.writer;
    try {
      final item = widget.item;
      if (item == null) {
        final colour = read.fields!['primary_color'] as String?;
        final made = await writer.create(
            {...read.fields!, ...colourFields(colour, _analysis, arabic: s.isArabic), 'status': _status});
        var said = s.saved;
        final photo = _photo;
        if (made.queued) {
          // Kept on the device (W11); a photo needs a connection, so it is added later.
          said = photo == null ? s.savedOffline : s.savedOfflinePhoto;
        } else if (photo != null) {
          try {
            await writer.addPhoto(made.id, photo.bytes, photo.filename, photo.contentType);
          } on ApiError {
            said = s.savedPhotoFailed; // the item is saved; the photo can be added from its page
          }
        }
        if (mounted) Navigator.of(context).pop(said);
      } else {
        // Only what changed: a field left as it was is not sent, so it cannot replace another
        // device's change to it (decision 6a).
        final before = {
          'name': item.name, 'category': item.category, 'primary_color': item.primaryColor,
          'purchase_date': item.purchaseDate, 'purchase_price': item.purchasePrice, 'currency': item.currency,
        };
        final changed = {
          for (final e in read.fields!.entries)
            if (e.value != before[e.key]) e.key: e.value,
        };
        final outcome = changed.isEmpty ? WriteOutcome.saved : await writer.update(item, changed);
        if (!mounted) return;
        if (outcome == WriteOutcome.reloaded) {
          setState(() => _message = s.reloaded);
        } else {
          Navigator.of(context).pop(switch (outcome) {
            WriteOutcome.replaced => s.replaced,
            WriteOutcome.queued => s.editedOffline,
            _ => s.edited,
          });
        }
      }
    } on ApiError catch (error) {
      if (mounted) setState(() => _message = error.offline ? s.needsConnection : s.conflict);
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final s = Strings.of(context);
    final adding = widget.item == null;
    Widget field(String key, TextEditingController c, String label,
            {String? hint, bool optional = false, TextInputType? type, TextDirection? direction}) =>
        Padding(
          padding: const EdgeInsets.only(bottom: DolabSpace.m),
          child: TextField(
            key: Key(key),
            controller: c,
            keyboardType: type,
            textDirection: direction,
            decoration: InputDecoration(labelText: optional ? '$label ${s.optional}' : label, hintText: hint),
          ),
        );
    return Scaffold(
      appBar: AppBar(title: Text(adding ? s.addTitle : s.editTitle)),
      body: ListView(
        padding: const EdgeInsets.all(DolabSpace.m),
        children: [
          field('name', _name, s.name, hint: s.namePlaceholder),
          field('category', _category, s.category, hint: s.categoryPlaceholder),
          _typePicker(s),
          if (adding) ..._photoPart(s),
          field('color', _color, s.color, hint: s.colorPlaceholder, optional: true),
          if (adding) ..._suggestions(s),
          if (adding)
            Padding(
              padding: const EdgeInsets.only(bottom: DolabSpace.m),
              child: DropdownButtonFormField<String>(
                key: const Key('status'),
                initialValue: _status,
                decoration: InputDecoration(labelText: s.statusLabel),
                items: [for (final code in creatable) DropdownMenuItem(value: code, child: Text(s.status(code)))],
                onChanged: (value) => setState(() => _status = value ?? 'available'),
              ),
            ),
          field('date', _date, s.purchaseDate,
              hint: s.dateHint, optional: true, type: TextInputType.datetime, direction: TextDirection.ltr),
          field('price', _price, s.price,
              optional: true, type: const TextInputType.numberWithOptions(decimal: true), direction: TextDirection.ltr),
          field('currency', _currency, s.currency,
              hint: s.currencyPlaceholder, optional: true, direction: TextDirection.ltr),
          if (_message != null)
            Padding(
              padding: const EdgeInsets.only(bottom: DolabSpace.m),
              child: Semantics(
                liveRegion: true,
                child: Text(_message!, key: const Key('form-message'), style: const TextStyle(fontWeight: FontWeight.w600)),
              ),
            ),
          FilledButton(
            key: const Key('save'),
            onPressed: _busy ? null : _save,
            child: Text(adding ? s.save : s.saveChanges),
          ),
          TextButton(onPressed: () => Navigator.of(context).pop(), child: Text(s.cancel)),
        ],
      ),
    );
  }

  /// The photo of the item: chosen from the camera or the gallery, one at a time (W5).
  List<Widget> _photoPart(Strings s) {
    final photo = _photo;
    return [
      Text(s.itemPhoto, style: const TextStyle(fontWeight: FontWeight.w600)),
      const SizedBox(height: DolabSpace.xs),
      Text(s.itemPhotoHint, style: const TextStyle(color: DolabColors.textSecondary)),
      const SizedBox(height: DolabSpace.s),
      if (photo != null)
        Padding(
          padding: const EdgeInsets.only(bottom: DolabSpace.s),
          child: Row(
            children: [
              SizedBox(
                width: 72,
                height: 72,
                child: Image.memory(
                  Uint8List.fromList(photo.bytes),
                  key: const Key('form-photo'),
                  fit: BoxFit.cover,
                  semanticLabel: s.itemPhoto,
                  errorBuilder: (context, error, stack) => const ColoredBox(
                    color: DolabColors.disabled,
                    child: Center(child: Icon(Icons.image_outlined, color: DolabColors.textSecondary)),
                  ),
                ),
              ),
              const SizedBox(width: DolabSpace.s),
              Expanded(child: Text(photo.filename, overflow: TextOverflow.ellipsis)),
              TextButton(
                key: const Key('remove-photo'),
                onPressed: _busy ? null : _removePhoto,
                child: Text(s.removePhoto),
              ),
            ],
          ),
        ),
      Row(
        children: [
          Expanded(
            child: OutlinedButton.icon(
              key: const Key('form-camera'),
              onPressed: _busy ? null : () => _choosePhoto(PhotoFrom.camera),
              icon: const Icon(Icons.photo_camera_outlined),
              label: Text(s.camera),
              style: _outlined,
            ),
          ),
          const SizedBox(width: DolabSpace.s),
          Expanded(
            child: OutlinedButton.icon(
              key: const Key('form-gallery'),
              onPressed: _busy ? null : () => _choosePhoto(PhotoFrom.gallery),
              icon: const Icon(Icons.photo_library_outlined),
              label: Text(s.gallery),
              style: _outlined,
            ),
          ),
        ],
      ),
      const SizedBox(height: DolabSpace.m),
    ];
  }

  /// What the reading found: the colours to pick from, how sure it is, and what in the photo may
  /// mislead it (W3, W4). Shown under the colour field it fills.
  List<Widget> _suggestions(Strings s) {
    Widget note(String text, {Key? key}) => Padding(
          padding: const EdgeInsets.only(bottom: DolabSpace.s),
          child: Text(text, key: key, style: const TextStyle(color: DolabColors.textSecondary)),
        );
    if (_reading) {
      return [Semantics(liveRegion: true, child: note(s.photoReading, key: const Key('photo-reading')))];
    }
    if (_readFailed) {
      return [Semantics(liveRegion: true, child: note(s.photoReadFailed, key: const Key('photo-read-failed')))];
    }
    final analysis = _analysis;
    if (analysis == null) return const [];
    final level = confidenceLevel(analysis.colorConfidence);
    return [
      if (analysis.colors.isNotEmpty) ...[
        Text(s.suggestedColours, style: const TextStyle(fontWeight: FontWeight.w600)),
        const SizedBox(height: DolabSpace.xs),
        Wrap(
          spacing: DolabSpace.s,
          runSpacing: DolabSpace.xs,
          children: [
            for (final colour in analysis.colors)
              _colourChip(s, colourName(colour, arabic: s.isArabic), colour.key),
          ],
        ),
        const SizedBox(height: DolabSpace.s),
      ],
      Semantics(
        liveRegion: true,
        child: note(level == 'low' ? s.unsureHint : s.suggestedHint(level), key: const Key('colour-hint')),
      ),
      for (final code in analysis.quality) note('• ${s.quality(code)}', key: Key('quality-$code')),
      const SizedBox(height: DolabSpace.s),
    ];
  }

  Widget _colourChip(Strings s, String name, String key) {
    final chosen = _color.text.trim() == name;
    return Semantics(
      label: s.useColour(name),
      button: true,
      selected: chosen,
      excludeSemantics: true,
      child: ChoiceChip(
        key: Key('colour-$key'),
        label: Text(name),
        selected: chosen,
        showCheckmark: false,
        selectedColor: DolabColors.primary,
        labelStyle: TextStyle(color: chosen ? DolabColors.background : DolabColors.textMain),
        shape: const RoundedRectangleBorder(side: BorderSide(color: DolabColors.primary)),
        onSelected: _busy ? null : (_) => setState(() => _color.text = name),
      ),
    );
  }

  /// The quick-pick list of types (decision D2-Q1): one press fills the type field, which the
  /// person can still edit or type freely.
  Widget _typePicker(Strings s) {
    final typed = _category.text.trim();
    return Padding(
      padding: const EdgeInsets.only(bottom: DolabSpace.m),
      child: Semantics(
        key: const Key('type-picker'),
        label: s.typeQuickPick,
        container: true,
        child: Wrap(
          spacing: DolabSpace.xs,
          runSpacing: DolabSpace.xs,
          children: [
            for (final type in itemTypes) _typeChip(s, typeName(type, arabic: s.isArabic), type.key, typed),
          ],
        ),
      ),
    );
  }

  Widget _typeChip(Strings s, String name, String key, String typed) {
    final chosen = typed == name;
    return Semantics(
      label: s.useType(name),
      button: true,
      selected: chosen,
      excludeSemantics: true,
      child: ChoiceChip(
        key: Key('type-$key'),
        label: Text(name),
        selected: chosen,
        showCheckmark: false,
        selectedColor: DolabColors.primary,
        labelStyle: TextStyle(color: chosen ? DolabColors.background : DolabColors.textMain),
        shape: const RoundedRectangleBorder(side: BorderSide(color: DolabColors.primary)),
        onSelected: _busy ? null : (_) => _category.text = name,
      ),
    );
  }
}
