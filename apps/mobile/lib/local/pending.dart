import 'dart:convert';

import 'package:dolab_api/dolab_api.dart';

/// A change made without a connection (W11), kept on the device until it reaches the server.
///
/// [key] is both the row's id and the Idempotency-Key it is sent with, so sending it twice
/// (an answer lost on the way) saves it once.
class PendingWrite {
  const PendingWrite({
    required this.key,
    required this.kind,
    required this.itemId,
    required this.fields,
    required this.madeAt,
    this.baseVersion,
    this.before = const {},
  });

  final String key;

  /// `create` or `update`.
  final String kind;
  final String itemId;

  /// A create: the new item's fields (without its id). An update: only the fields changed.
  final Map<String, Object?> fields;

  /// An update: the item version the change was made on.
  final String? baseVersion;

  /// An update: each changed field's value as it was when the change was made. With it the
  /// sync can tell a field that another device changed later (that later value is kept).
  final Map<String, Object?> before;

  final DateTime madeAt;

  bool get isCreate => kind == 'create';

  Map<String, Object?> toJson() => {
        'key': key,
        'kind': kind,
        'item_id': itemId,
        'fields': fields,
        'base_version': baseVersion,
        'before': before,
        'made_at': madeAt.toUtc().toIso8601String(),
      };

  factory PendingWrite.fromJson(Map<String, dynamic> json) => PendingWrite(
        key: json['key'] as String,
        kind: json['kind'] as String,
        itemId: json['item_id'] as String,
        fields: Map<String, Object?>.from(json['fields'] as Map),
        baseVersion: json['base_version'] as String?,
        before: Map<String, Object?>.from(json['before'] as Map? ?? const {}),
        madeAt: DateTime.parse(json['made_at'] as String),
      );

  String encode() => jsonEncode(toJson());

  static PendingWrite decode(String text) => PendingWrite.fromJson(jsonDecode(text) as Map<String, dynamic>);

  PendingWrite withFields(Map<String, Object?> more, {Map<String, Object?> before = const {}}) => PendingWrite(
        key: key,
        kind: kind,
        itemId: itemId,
        fields: {...fields, ...more},
        madeAt: madeAt,
        baseVersion: baseVersion,
        // The first value a field had is what it was based on.
        before: {...before, ...this.before},
      );
}

/// The item a pending create shows as, until the server has it.
ItemOut pendingItem(PendingWrite create) {
  final at = create.madeAt.toUtc().toIso8601String();
  return ItemOut.fromJson({
    'status': 'available',
    'primary_color': null,
    'secondary_colors': <String>[],
    'color_confidence': null,
    'color_confirmed': false,
    'purchase_date': null,
    'purchase_price': null,
    'currency': null,
    ...create.fields,
    'id': create.itemId,
    'cost_per_wear': null,
    'wear_count': 0,
    'last_worn_at': null,
    'added_at': at,
    'updated_at': at,
    'cover_thumb_url': null,
    'version': '',
  });
}

/// The synced items with the device's pending changes on top: what the screens show. An
/// update to an item the server no longer has is not shown (an old change never brings back
/// what was deleted).
List<ItemOut> withPending(List<ItemOut> synced, List<PendingWrite> pending) {
  final byId = {for (final item in synced) item.id: item};
  for (final write in pending) {
    if (write.isCreate) {
      byId[write.itemId] = pendingItem(write);
    } else {
      final item = byId[write.itemId];
      if (item != null) byId[write.itemId] = ItemOut.fromJson({...item.toJson(), ...write.fields});
    }
  }
  return byId.values.toList()
    ..sort((a, b) {
      final byDate = a.addedAt.compareTo(b.addedAt);
      return byDate != 0 ? byDate : a.id.compareTo(b.id);
    });
}
