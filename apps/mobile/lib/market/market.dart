import 'package:dolab_api/dolab_api.dart';

import '../api/api_client.dart';
import '../items/item_types.dart';
import '../strings.dart';
import '../stylist/stylist.dart';

/// The market in the app (phase 4, part 4c; docs/proposals/phase-4-market.md). The rules and the
/// publishing cycle are on the server; this file words them and checks a listing before it is
/// sent, as the website does (apps/web/lib/market.ts).

/// An item can be listed only from these statuses (services/api/app/transitions.py).
const sellable = ['available', 'stored'];

bool canSell(String status) => sellable.contains(status);

/// The listing's condition, in the order the screens offer them.
const listingKinds = ['new', 'used', 'heritage'];

/// The same limits as the server (services/api/app/schemas.py ListingIn and ReviewIn).
const titleMax = 80;
const descriptionMax = 500;
const sizeMax = 20;
const reasonMax = 200;

/// A listing's steps before it ends (services/api/app/market.py OPEN): it can still be withdrawn.
const openSteps = ['uploaded', 'auto_checked', 'content_reviewed', 'seller_confirmed', 'published', 'reserved'];

/// The steps in which others see the listing (market.py VISIBLE): buyers write about it or order it.
const visibleSteps = ['published', 'reserved'];

/// The same limits as the server (schemas.py MessageIn, OrderIn, RatingIn, ReportIn).
const messageMax = 1000;
const noteMax = 300;
const commentMax = 300;
const detailsMax = 300;

/// The reasons a listing can be reported for (schemas.py ReportReason), in the order shown.
const reportReasons = ['not_clothing', 'offensive', 'fraud', 'duplicate', 'other'];

/// What this side can do with an order now, in the order the buttons show (the server checks
/// again): the seller accepts or declines a request, then completes the sale once it is handed
/// over; either side cancels while the order is open.
List<String> orderActions(OrderOut order) {
  final seller = order.role == 'seller';
  if (order.status == 'requested') return seller ? const ['accept', 'decline'] : const ['cancel'];
  if (order.status == 'accepted') return seller ? const ['complete', 'cancel'] : const ['cancel'];
  return const [];
}

/// The buyer rates the seller once the sale is done.
bool canRate(OrderOut order) => order.status == 'completed' && order.role == 'buyer';

/// How an order's state reads to this side, with who cancelled it.
String orderStateText(OrderOut order, Strings s) {
  if (order.status != 'cancelled') return s.market('orderState.${order.status}');
  if (order.cancelledBy == 'market') return s.market('cancelledByMarket');
  return order.cancelledBy == order.role ? s.market('cancelledByYou') : s.market('cancelledByOther.${order.role}');
}

/// The seller's rating as text, in Western digits; null before the first rating.
String? ratingText(ListingOut listing, Strings s) {
  final average = listing.sellerRating;
  final count = listing.sellerRatings ?? 0;
  if (average == null || count == 0) return null;
  final value = double.tryParse(average);
  if (value == null) return null;
  final shown = value == value.roundToDouble() ? value.toStringAsFixed(0) : value.toStringAsFixed(1);
  return s.marketSellerRating(shown, count);
}

/// A message, trimmed: null when it can be sent, or why not.
String? messageError(String body, Strings s) {
  final trimmed = body.trim();
  if (trimmed.isEmpty) return s.market('messageRequired');
  if (trimmed.length > messageMax) return s.tooLongMax(messageMax);
  return null;
}

/// The person has not chosen their country yet, or the listing is in another country (phase 4e;
/// services/api/app/market.py).
const countryNeeded = 'country_needed';
const otherCountry = 'other_country';

/// The words for a refused market request: offline, too many (429), or unexpected.
String marketErrorText(ApiError error, Strings s) => error.offline
    ? s.needsConnection
    : error.code == countryNeeded
        ? s.market('countryFirst')
        : error.code == otherCountry
            ? s.market('otherCountry')
            : error.status == 429
                ? s.market('tooMany')
                : s.unexpected;

String orderPriceText(OrderOut order) => '${order.price} ${order.currency}';

bool canWithdraw(ListingOut listing) => listing.mine && openSteps.contains(listing.reviewStatus);

bool canConfirm(ListingOut listing) => listing.mine && listing.reviewStatus == 'content_reviewed';

/// Whether the market is open, and whether this account reviews it. A failure reads as closed,
/// so nothing about the market shows when it cannot be reached.
Future<MarketStatusOut> marketStatus(ApiClient api) async {
  try {
    final answer = await api.send('GET', '/v1/market');
    return MarketStatusOut.fromJson(answer! as Map<String, dynamic>);
  } on ApiError {
    return const MarketStatusOut(open: false, reviewer: false);
  }
}

/// The type's name in the screen's language, or its key when this version does not know it.
/// The type of a listing whose item's type is not on the quick-pick list (phase 4g).
const otherType = 'other';

String typeLabel(String key, Strings s) {
  if (key == otherType) return s.market('otherType');
  for (final type in itemTypes) {
    if (type.key == key) return typeName(type, arabic: s.isArabic);
  }
  return key;
}

String priceText(ListingOut listing) => '${listing.price} ${listing.currency}';

/// What the seller typed. Errors are by field: title, description, price, currency, size.
class ListingForm {
  ListingForm({
    this.title = '',
    this.description = '',
    this.price = '',
    this.currency = '',
    this.size = '',
    this.kind = 'used',
  });

  String title;
  String description;
  String price;
  String currency;
  String size;
  String kind;
}

final _price = RegExp(r'^\d{1,10}(\.\d{1,2})?$');
final _currency = RegExp(r'^[A-Za-z]{3}$');

/// The form's problems, by field, worded for the screen. Empty when it can be sent.
Map<String, String> validateListing(ListingForm form, Strings s) {
  final errors = <String, String>{};
  final title = form.title.trim();
  if (title.isEmpty) {
    errors['title'] = s.required;
  } else if (title.length > titleMax) {
    errors['title'] = s.tooLongMax(titleMax);
  }
  if (form.description.trim().length > descriptionMax) errors['description'] = s.tooLongMax(descriptionMax);
  final price = form.price.trim();
  if (price.isEmpty) {
    errors['price'] = s.required;
  } else if (!_price.hasMatch(price) || double.parse(price) <= 0) {
    errors['price'] = s.market('priceError');
  }
  final currency = form.currency.trim();
  if (currency.isEmpty) {
    errors['currency'] = s.required;
  } else if (!_currency.hasMatch(currency)) {
    errors['currency'] = s.market('currencyError');
  }
  if (form.size.trim().length > sizeMax) errors['size'] = s.tooLongMax(sizeMax);
  return errors;
}

/// The API's body for a new listing from a checked form.
Map<String, dynamic> listingBody(String itemId, ListingForm form) {
  final description = form.description.trim();
  final size = form.size.trim();
  return ListingIn(
    itemId: itemId,
    title: form.title.trim(),
    description: description.isEmpty ? null : description,
    price: form.price.trim(),
    currency: form.currency.trim().toUpperCase(),
    size: size.isEmpty ? null : size,
    kind: form.kind,
  ).toJson();
}

/// Why a listing was rejected, for its seller. The automatic check's reason about the quick list,
/// on listings it rejected before phase 4g, becomes a sentence in the screen's language; a
/// reviewer's reason is shown as written.
String rejectText(String? reason, Strings s) {
  if (reason == null || reason.isEmpty) return '';
  if (reason.contains('quick-pick')) return s.market('notClothing');
  return reason;
}

/// What the reviewer is told about a listing the automatic check could not vouch for (phase 4g),
/// or null for one it passed.
String? reviewFlag(ListingOut listing, Strings s) {
  if (listing.autoFlagged != true) return null;
  final typed = listing.typedType;
  return typed == null || typed.isEmpty
      ? s.market('reviewFlagNoType')
      : s.market('reviewFlag').replaceAll('{type}', typed);
}

/// The colour's name, from the palette keys the server uses.
String? colourLabel(String? key, Strings s) => key == null ? null : paletteName(key, s);
