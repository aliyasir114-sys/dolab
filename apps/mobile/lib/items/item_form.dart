import 'package:dolab_api/dolab_api.dart';
import 'package:material_ui/material_ui.dart';

import '../api/api_client.dart';
import '../services.dart';
import '../strings.dart';
import '../theme.dart';
import 'item_writer.dart';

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

  @override
  void dispose() {
    for (final c in [_name, _category, _color, _date, _price, _currency]) {
      c.dispose();
    }
    super.dispose();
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
        await writer.create({...read.fields!, 'status': _status});
        if (mounted) Navigator.of(context).pop(s.saved);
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
          Navigator.of(context).pop(outcome == WriteOutcome.replaced ? s.replaced : s.edited);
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
          field('color', _color, s.color, hint: s.colorPlaceholder, optional: true),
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
}
