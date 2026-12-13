/// The quick-pick list of item types (decision D2-Q1, chosen by Ali on 2026-12-13). The same
/// list as the website's apps/web/lib/item-types.ts: one press fills the type field, and the
/// person can still type any other type.
typedef ItemType = ({String key, String ar, String en});

const List<ItemType> itemTypes = [
  (key: 'shirt', ar: 'قميص', en: 'Shirt'),
  (key: 'tshirt', ar: 'تيشيرت', en: 'T-shirt'),
  (key: 'trousers', ar: 'بنطلون', en: 'Trousers'),
  (key: 'jeans', ar: 'جينز', en: 'Jeans'),
  (key: 'jalabiya', ar: 'جلابية', en: 'Jalabiya'),
  (key: 'toob', ar: 'توب', en: 'Toob'),
  (key: 'abaya', ar: 'عباية', en: 'Abaya'),
  (key: 'dress', ar: 'فستان', en: 'Dress'),
  (key: 'skirt', ar: 'تنورة', en: 'Skirt'),
  (key: 'jacket', ar: 'جاكيت', en: 'Jacket'),
  (key: 'sweater', ar: 'سويتر', en: 'Sweater'),
  (key: 'headscarf', ar: 'طرحة', en: 'Headscarf'),
  (key: 'imma', ar: 'عِمّة', en: 'Imma'),
  (key: 'cap', ar: 'طاقية', en: 'Cap'),
  (key: 'shoes', ar: 'حذاء', en: 'Shoes'),
  (key: 'sandals', ar: 'صندل', en: 'Sandals'),
  (key: 'bag', ar: 'شنطة', en: 'Bag'),
];

/// The type's name in the screen's language.
String typeName(ItemType type, {required bool arabic}) => arabic ? type.ar : type.en;
