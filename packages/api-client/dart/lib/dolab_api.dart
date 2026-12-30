// Generated from services/api/openapi.json by packages/api-client/generate.py. Do not edit.
// API DOLAB API 0.1.0
// ignore_for_file: unnecessary_null_comparison

library;

class AccountPatch {
  const AccountPatch({
    this.country,
    this.locale,
    this.timezone,
    this.unwornDays,
  });

  /// JSON `country`.
  final String? country;
  /// JSON `locale`.
  final String? locale;
  /// JSON `timezone`.
  final String? timezone;
  /// JSON `unworn_days`.
  final int? unwornDays;

  factory AccountPatch.fromJson(Map<String, dynamic> json) => AccountPatch(
        country: json["country"] == null ? null : json["country"] as String,
        locale: json["locale"] == null ? null : json["locale"] as String,
        timezone: json["timezone"] == null ? null : json["timezone"] as String,
        unwornDays: json["unworn_days"] == null ? null : (json["unworn_days"] as num).toInt(),
      );

  Map<String, dynamic> toJson() => <String, dynamic>{
        if (country != null) "country": country!,
        if (locale != null) "locale": locale!,
        if (timezone != null) "timezone": timezone!,
        if (unwornDays != null) "unworn_days": unwornDays!,
      };
}

/// An admin makes an account a designer, or an individual again (M1, H3; notice #219)
/// The store type is not set from here.
class AccountTypeIn {
  const AccountTypeIn({
    required this.accountType,
  });

  /// JSON `account_type`.
  final String accountType;

  factory AccountTypeIn.fromJson(Map<String, dynamic> json) => AccountTypeIn(
        accountType: json["account_type"] as String,
      );

  Map<String, dynamic> toJson() => <String, dynamic>{
        "account_type": accountType,
      };
}

/// The admin panel's counts (X1; phase 4f)
/// Numbers only: nothing about any one person
/// The "today" counts are for the admin's own day, in their time zone.
class AdminOverviewOut {
  const AdminOverviewOut({
    required this.approvedToday,
    required this.donatedItems,
    required this.donations,
    required this.items,
    required this.listings,
    required this.marketOpen,
    required this.openReports,
    required this.orders,
    required this.rejectedToday,
    required this.users,
    required this.usersNew30Days,
    required this.usersNew7Days,
  });

  /// JSON `approved_today`.
  final int approvedToday;
  /// JSON `donated_items`.
  final int donatedItems;
  /// JSON `donations`.
  final int donations;
  /// JSON `items`.
  final int items;
  /// JSON `listings`.
  final Map<String, dynamic> listings;
  /// JSON `market_open`.
  final bool marketOpen;
  /// JSON `open_reports`.
  final int openReports;
  /// JSON `orders`.
  final Map<String, dynamic> orders;
  /// JSON `rejected_today`.
  final int rejectedToday;
  /// JSON `users`.
  final int users;
  /// JSON `users_new_30_days`.
  final int usersNew30Days;
  /// JSON `users_new_7_days`.
  final int usersNew7Days;

  factory AdminOverviewOut.fromJson(Map<String, dynamic> json) => AdminOverviewOut(
        approvedToday: (json["approved_today"] as num).toInt(),
        donatedItems: (json["donated_items"] as num).toInt(),
        donations: (json["donations"] as num).toInt(),
        items: (json["items"] as num).toInt(),
        listings: json["listings"] as Map<String, dynamic>,
        marketOpen: json["market_open"] as bool,
        openReports: (json["open_reports"] as num).toInt(),
        orders: json["orders"] as Map<String, dynamic>,
        rejectedToday: (json["rejected_today"] as num).toInt(),
        users: (json["users"] as num).toInt(),
        usersNew30Days: (json["users_new_30_days"] as num).toInt(),
        usersNew7Days: (json["users_new_7_days"] as num).toInt(),
      );

  Map<String, dynamic> toJson() => <String, dynamic>{
        "approved_today": approvedToday,
        "donated_items": donatedItems,
        "donations": donations,
        "items": items,
        "listings": listings,
        "market_open": marketOpen,
        "open_reports": openReports,
        "orders": orders,
        "rejected_today": rejectedToday,
        "users": users,
        "users_new_30_days": usersNew30Days,
        "users_new_7_days": usersNew7Days,
      };
}

/// Whether this account sees the admin panel (DOLAB_ADMINS; phase 4f).
class AdminStatusOut {
  const AdminStatusOut({
    required this.admin,
  });

  /// JSON `admin`.
  final bool admin;

  factory AdminStatusOut.fromJson(Map<String, dynamic> json) => AdminStatusOut(
        admin: json["admin"] as bool,
      );

  Map<String, dynamic> toJson() => <String, dynamic>{
        "admin": admin,
      };
}

/// One account in the admin panel's list: who it is and how much it holds, never what (no item, photo, message or order).
class AdminUserOut {
  const AdminUserOut({
    required this.accountType,
    this.country,
    required this.createdAt,
    required this.email,
    required this.id,
    required this.items,
    required this.listings,
    required this.locale,
    required this.openReports,
  });

  /// JSON `account_type`.
  final String accountType;
  /// JSON `country`.
  final String? country;
  /// JSON `created_at`.
  final DateTime createdAt;
  /// JSON `email`.
  final String email;
  /// JSON `id`.
  final String id;
  /// JSON `items`.
  final int items;
  /// JSON `listings`.
  final int listings;
  /// JSON `locale`.
  final String locale;
  /// JSON `open_reports`.
  final int openReports;

  factory AdminUserOut.fromJson(Map<String, dynamic> json) => AdminUserOut(
        accountType: json["account_type"] as String,
        country: json["country"] == null ? null : json["country"] as String,
        createdAt: DateTime.parse(json["created_at"] as String),
        email: json["email"] as String,
        id: json["id"] as String,
        items: (json["items"] as num).toInt(),
        listings: (json["listings"] as num).toInt(),
        locale: json["locale"] as String,
        openReports: (json["open_reports"] as num).toInt(),
      );

  Map<String, dynamic> toJson() => <String, dynamic>{
        "account_type": accountType,
        if (country != null) "country": country!,
        "created_at": createdAt.toIso8601String(),
        "email": email,
        "id": id,
        "items": items,
        "listings": listings,
        "locale": locale,
        "open_reports": openReports,
      };
}

class Body_analyze_photo_v1_photos_analyze_post {
  const Body_analyze_photo_v1_photos_analyze_post({
    required this.file,
  });

  /// JSON `file`.
  final String file;

  factory Body_analyze_photo_v1_photos_analyze_post.fromJson(Map<String, dynamic> json) => Body_analyze_photo_v1_photos_analyze_post(
        file: json["file"] as String,
      );

  Map<String, dynamic> toJson() => <String, dynamic>{
        "file": file,
      };
}

class Body_upload_photo_v1_items__item_id__photos_post {
  const Body_upload_photo_v1_items__item_id__photos_post({
    required this.file,
  });

  /// JSON `file`.
  final String file;

  factory Body_upload_photo_v1_items__item_id__photos_post.fromJson(Map<String, dynamic> json) => Body_upload_photo_v1_items__item_id__photos_post(
        file: json["file"] as String,
      );

  Map<String, dynamic> toJson() => <String, dynamic>{
        "file": file,
      };
}

class ChangePasswordIn {
  const ChangePasswordIn({
    required this.currentPassword,
    required this.newPassword,
  });

  /// JSON `current_password`.
  final String currentPassword;
  /// JSON `new_password`.
  final String newPassword;

  factory ChangePasswordIn.fromJson(Map<String, dynamic> json) => ChangePasswordIn(
        currentPassword: json["current_password"] as String,
        newPassword: json["new_password"] as String,
      );

  Map<String, dynamic> toJson() => <String, dynamic>{
        "current_password": currentPassword,
        "new_password": newPassword,
      };
}

/// A conversation with its messages, oldest first: the latest ones, or those after `after`.
class ConversationDetailOut {
  const ConversationDetailOut({
    required this.createdAt,
    required this.id,
    required this.lastMessageAt,
    required this.listingId,
    required this.messageCount,
    required this.messages,
    required this.open,
    required this.role,
    required this.title,
    required this.unread,
  });

  /// JSON `created_at`.
  final DateTime createdAt;
  /// JSON `id`.
  final String id;
  /// JSON `last_message_at`.
  final DateTime lastMessageAt;
  /// JSON `listing_id`.
  final String? listingId;
  /// JSON `message_count`.
  final int messageCount;
  /// JSON `messages`.
  final List<MessageOut> messages;
  /// JSON `open`.
  final bool open;
  /// JSON `role`.
  final String role;
  /// JSON `title`.
  final String title;
  /// JSON `unread`.
  final int unread;

  factory ConversationDetailOut.fromJson(Map<String, dynamic> json) => ConversationDetailOut(
        createdAt: DateTime.parse(json["created_at"] as String),
        id: json["id"] as String,
        lastMessageAt: DateTime.parse(json["last_message_at"] as String),
        listingId: json["listing_id"] == null ? null : json["listing_id"] as String,
        messageCount: (json["message_count"] as num).toInt(),
        messages: (json["messages"] as List<dynamic>).map((e) => MessageOut.fromJson(e as Map<String, dynamic>)).toList(),
        open: json["open"] as bool,
        role: json["role"] as String,
        title: json["title"] as String,
        unread: (json["unread"] as num).toInt(),
      );

  Map<String, dynamic> toJson() => <String, dynamic>{
        "created_at": createdAt.toIso8601String(),
        "id": id,
        "last_message_at": lastMessageAt.toIso8601String(),
        if (listingId != null) "listing_id": listingId!,
        "message_count": messageCount,
        "messages": messages.map((e) => e.toJson()).toList(),
        "open": open,
        "role": role,
        "title": title,
        "unread": unread,
      };
}

/// A conversation as one side sees it
/// role is this person's side (buyer or seller); the other side is only «the seller» or «the buyer» (D4-Q5)
/// listing_id is empty once the listing is gone
/// open says whether messages can still be sent: while the listing is published or reserved.
class ConversationOut {
  const ConversationOut({
    required this.createdAt,
    required this.id,
    required this.lastMessageAt,
    required this.listingId,
    required this.messageCount,
    required this.open,
    required this.role,
    required this.title,
    required this.unread,
  });

  /// JSON `created_at`.
  final DateTime createdAt;
  /// JSON `id`.
  final String id;
  /// JSON `last_message_at`.
  final DateTime lastMessageAt;
  /// JSON `listing_id`.
  final String? listingId;
  /// JSON `message_count`.
  final int messageCount;
  /// JSON `open`.
  final bool open;
  /// JSON `role`.
  final String role;
  /// JSON `title`.
  final String title;
  /// JSON `unread`.
  final int unread;

  factory ConversationOut.fromJson(Map<String, dynamic> json) => ConversationOut(
        createdAt: DateTime.parse(json["created_at"] as String),
        id: json["id"] as String,
        lastMessageAt: DateTime.parse(json["last_message_at"] as String),
        listingId: json["listing_id"] == null ? null : json["listing_id"] as String,
        messageCount: (json["message_count"] as num).toInt(),
        open: json["open"] as bool,
        role: json["role"] as String,
        title: json["title"] as String,
        unread: (json["unread"] as num).toInt(),
      );

  Map<String, dynamic> toJson() => <String, dynamic>{
        "created_at": createdAt.toIso8601String(),
        "id": id,
        "last_message_at": lastMessageAt.toIso8601String(),
        if (listingId != null) "listing_id": listingId!,
        "message_count": messageCount,
        "open": open,
        "role": role,
        "title": title,
        "unread": unread,
      };
}

/// The buyer's first message about a published listing (M6)
/// Starts the conversation, or adds to the one the buyer already has about that listing.
class ConversationStartIn {
  const ConversationStartIn({
    required this.body,
    required this.listingId,
  });

  /// JSON `body`.
  final String body;
  /// JSON `listing_id`.
  final String listingId;

  factory ConversationStartIn.fromJson(Map<String, dynamic> json) => ConversationStartIn(
        body: json["body"] as String,
        listingId: json["listing_id"] as String,
      );

  Map<String, dynamic> toJson() => <String, dynamic>{
        "body": body,
        "listing_id": listingId,
      };
}

class DashboardOut {
  const DashboardOut({
    required this.activeItems,
    required this.byStatus,
    required this.colors,
    required this.totalItems,
    this.unwornDays,
    this.unwornItems,
    required this.usageRatio,
    required this.wornThisMonth,
  });

  /// JSON `active_items`.
  final int activeItems;
  /// JSON `by_status`.
  final Map<String, dynamic> byStatus;
  /// JSON `colors`.
  final Map<String, dynamic> colors;
  /// JSON `total_items`.
  final int totalItems;
  /// JSON `unworn_days`.
  final int? unwornDays;
  /// JSON `unworn_items`.
  final int? unwornItems;
  /// JSON `usage_ratio`.
  final double? usageRatio;
  /// JSON `worn_this_month`.
  final int wornThisMonth;

  factory DashboardOut.fromJson(Map<String, dynamic> json) => DashboardOut(
        activeItems: (json["active_items"] as num).toInt(),
        byStatus: json["by_status"] as Map<String, dynamic>,
        colors: json["colors"] as Map<String, dynamic>,
        totalItems: (json["total_items"] as num).toInt(),
        unwornDays: json["unworn_days"] == null ? null : (json["unworn_days"] as num).toInt(),
        unwornItems: json["unworn_items"] == null ? null : (json["unworn_items"] as num).toInt(),
        usageRatio: json["usage_ratio"] == null ? null : (json["usage_ratio"] as num).toDouble(),
        wornThisMonth: (json["worn_this_month"] as num).toInt(),
      );

  Map<String, dynamic> toJson() => <String, dynamic>{
        "active_items": activeItems,
        "by_status": byStatus,
        "colors": colors,
        "total_items": totalItems,
        if (unwornDays != null) "unworn_days": unwornDays!,
        if (unwornItems != null) "unworn_items": unwornItems!,
        if (usageRatio != null) "usage_ratio": usageRatio!,
        "worn_this_month": wornThisMonth,
      };
}

/// A design made from an item in the designer's own wardrobe (H3; notice #219): its photos are the item's
/// country is a country of the heritage content and dress_key, if given, one of its dresses
/// Plain text; no link field.
class DesignIn {
  const DesignIn({
    required this.country,
    this.description,
    this.dressKey,
    required this.itemId,
    required this.title,
  });

  /// JSON `country`.
  final String country;
  /// JSON `description`.
  final String? description;
  /// JSON `dress_key`.
  final String? dressKey;
  /// JSON `item_id`.
  final String itemId;
  /// JSON `title`.
  final String title;

  factory DesignIn.fromJson(Map<String, dynamic> json) => DesignIn(
        country: json["country"] as String,
        description: json["description"] == null ? null : json["description"] as String,
        dressKey: json["dress_key"] == null ? null : json["dress_key"] as String,
        itemId: json["item_id"] as String,
        title: json["title"] as String,
      );

  Map<String, dynamic> toJson() => <String, dynamic>{
        "country": country,
        if (description != null) "description": description!,
        if (dressKey != null) "dress_key": dressKey!,
        "item_id": itemId,
        "title": title,
      };
}

/// A design in the "Heritage Renewed" corner (H3; notice #219)
/// Others see only published designs, and nothing about the designer but mine=false: an account has no public name, and its email address is never shown (as with a listing's seller)
/// On the designer's own designs (mine=true) item_id, review_status and reject_reason are filled; a reviewer sees them too
/// published_at is when a reviewer approved it.
class DesignOut {
  const DesignOut({
    required this.country,
    required this.createdAt,
    required this.description,
    required this.dressKey,
    required this.id,
    this.itemId,
    required this.mine,
    required this.photos,
    required this.publishedAt,
    this.rejectReason,
    this.reviewStatus,
    required this.title,
  });

  /// JSON `country`.
  final String country;
  /// JSON `created_at`.
  final DateTime createdAt;
  /// JSON `description`.
  final String? description;
  /// JSON `dress_key`.
  final String? dressKey;
  /// JSON `id`.
  final String id;
  /// JSON `item_id`.
  final String? itemId;
  /// JSON `mine`.
  final bool mine;
  /// JSON `photos`.
  final List<ListingPhotoOut> photos;
  /// JSON `published_at`.
  final DateTime? publishedAt;
  /// JSON `reject_reason`.
  final String? rejectReason;
  /// JSON `review_status`.
  final String? reviewStatus;
  /// JSON `title`.
  final String title;

  factory DesignOut.fromJson(Map<String, dynamic> json) => DesignOut(
        country: json["country"] as String,
        createdAt: DateTime.parse(json["created_at"] as String),
        description: json["description"] == null ? null : json["description"] as String,
        dressKey: json["dress_key"] == null ? null : json["dress_key"] as String,
        id: json["id"] as String,
        itemId: json["item_id"] == null ? null : json["item_id"] as String,
        mine: json["mine"] as bool,
        photos: (json["photos"] as List<dynamic>).map((e) => ListingPhotoOut.fromJson(e as Map<String, dynamic>)).toList(),
        publishedAt: json["published_at"] == null ? null : DateTime.parse(json["published_at"] as String),
        rejectReason: json["reject_reason"] == null ? null : json["reject_reason"] as String,
        reviewStatus: json["review_status"] == null ? null : json["review_status"] as String,
        title: json["title"] as String,
      );

  Map<String, dynamic> toJson() => <String, dynamic>{
        "country": country,
        "created_at": createdAt.toIso8601String(),
        if (description != null) "description": description!,
        if (dressKey != null) "dress_key": dressKey!,
        "id": id,
        if (itemId != null) "item_id": itemId!,
        "mine": mine,
        "photos": photos.map((e) => e.toJson()).toList(),
        if (publishedAt != null) "published_at": publishedAt!.toIso8601String(),
        if (rejectReason != null) "reject_reason": rejectReason!,
        if (reviewStatus != null) "review_status": reviewStatus!,
        "title": title,
      };
}

/// Whether this account may publish designs (an admin made it a designer) and whether it reviews them (a market reviewer or an admin)
/// The corner does not depend on the market being open.
class DesignStatusOut {
  const DesignStatusOut({
    required this.designer,
    required this.reviewer,
  });

  /// JSON `designer`.
  final bool designer;
  /// JSON `reviewer`.
  final bool reviewer;

  factory DesignStatusOut.fromJson(Map<String, dynamic> json) => DesignStatusOut(
        designer: json["designer"] as bool,
        reviewer: json["reviewer"] as bool,
      );

  Map<String, dynamic> toJson() => <String, dynamic>{
        "designer": designer,
        "reviewer": reviewer,
      };
}

/// A suggested outfit turned down (S5), by its id from GET /outfits/today.
class DismissIn {
  const DismissIn({
    required this.outfitId,
  });

  /// JSON `outfit_id`.
  final String outfitId;

  factory DismissIn.fromJson(Map<String, dynamic> json) => DismissIn(
        outfitId: json["outfit_id"] as String,
      );

  Map<String, dynamic> toJson() => <String, dynamic>{
        "outfit_id": outfitId,
      };
}

class DonationIn {
  const DonationIn({
    required this.itemIds,
    this.recipientName,
    required this.recipientType,
  });

  /// JSON `item_ids`.
  final List<String> itemIds;
  /// JSON `recipient_name`.
  final String? recipientName;
  /// JSON `recipient_type`.
  final String recipientType;

  factory DonationIn.fromJson(Map<String, dynamic> json) => DonationIn(
        itemIds: (json["item_ids"] as List<dynamic>).map((e) => e as String).toList(),
        recipientName: json["recipient_name"] == null ? null : json["recipient_name"] as String,
        recipientType: json["recipient_type"] as String,
      );

  Map<String, dynamic> toJson() => <String, dynamic>{
        "item_ids": itemIds.map((e) => e).toList(),
        if (recipientName != null) "recipient_name": recipientName!,
        "recipient_type": recipientType,
      };
}

class DonationOut {
  const DonationOut({
    required this.confirmedAt,
    required this.id,
    required this.itemIds,
    required this.recipientName,
    required this.recipientType,
  });

  /// JSON `confirmed_at`.
  final DateTime confirmedAt;
  /// JSON `id`.
  final String id;
  /// JSON `item_ids`.
  final List<String> itemIds;
  /// JSON `recipient_name`.
  final String? recipientName;
  /// JSON `recipient_type`.
  final String recipientType;

  factory DonationOut.fromJson(Map<String, dynamic> json) => DonationOut(
        confirmedAt: DateTime.parse(json["confirmed_at"] as String),
        id: json["id"] as String,
        itemIds: (json["item_ids"] as List<dynamic>).map((e) => e as String).toList(),
        recipientName: json["recipient_name"] == null ? null : json["recipient_name"] as String,
        recipientType: json["recipient_type"] as String,
      );

  Map<String, dynamic> toJson() => <String, dynamic>{
        "confirmed_at": confirmedAt.toIso8601String(),
        "id": id,
        "item_ids": itemIds.map((e) => e).toList(),
        if (recipientName != null) "recipient_name": recipientName!,
        "recipient_type": recipientType,
      };
}

/// A field another write changed since base_version, that this PATCH changed again
/// This PATCH's value was applied (decision 6a); server_value_replaced is the one it replaced.
class FieldConflict {
  const FieldConflict({
    required this.field,
    required this.serverValueReplaced,
    required this.yourValue,
  });

  /// JSON `field`.
  final String field;
  /// JSON `server_value_replaced`.
  final Object serverValueReplaced;
  /// JSON `your_value`.
  final Object yourValue;

  factory FieldConflict.fromJson(Map<String, dynamic> json) => FieldConflict(
        field: json["field"] as String,
        serverValueReplaced: json["server_value_replaced"] as Object,
        yourValue: json["your_value"] as Object,
      );

  Map<String, dynamic> toJson() => <String, dynamic>{
        "field": field,
        "server_value_replaced": serverValueReplaced,
        "your_value": yourValue,
      };
}

class ForgotPasswordIn {
  const ForgotPasswordIn({
    required this.email,
  });

  /// JSON `email`.
  final String email;

  factory ForgotPasswordIn.fromJson(Map<String, dynamic> json) => ForgotPasswordIn(
        email: json["email"] as String,
      );

  Map<String, dynamic> toJson() => <String, dynamic>{
        "email": email,
      };
}

class HTTPValidationError {
  const HTTPValidationError({
    this.detail,
  });

  /// JSON `detail`.
  final List<ValidationError>? detail;

  factory HTTPValidationError.fromJson(Map<String, dynamic> json) => HTTPValidationError(
        detail: json["detail"] == null ? null : (json["detail"] as List<dynamic>).map((e) => ValidationError.fromJson(e as Map<String, dynamic>)).toList(),
      );

  Map<String, dynamic> toJson() => <String, dynamic>{
        if (detail != null) "detail": detail!.map((e) => e.toJson()).toList(),
      };
}

/// Everything at once, for reading without a connection.
class HeritageAllOut {
  const HeritageAllOut({
    required this.countries,
    required this.version,
  });

  /// JSON `countries`.
  final List<HeritageCountry> countries;
  /// JSON `version`.
  final String version;

  factory HeritageAllOut.fromJson(Map<String, dynamic> json) => HeritageAllOut(
        countries: (json["countries"] as List<dynamic>).map((e) => HeritageCountry.fromJson(e as Map<String, dynamic>)).toList(),
        version: json["version"] as String,
      );

  Map<String, dynamic> toJson() => <String, dynamic>{
        "countries": countries.map((e) => e.toJson()).toList(),
        "version": version,
      };
}

/// One country's traditional dress (H2), with the sources each entry was written from.
class HeritageCountry {
  const HeritageCountry({
    required this.country,
    required this.dresses,
  });

  /// JSON `country`.
  final String country;
  /// JSON `dresses`.
  final List<HeritageDress> dresses;

  factory HeritageCountry.fromJson(Map<String, dynamic> json) => HeritageCountry(
        country: json["country"] as String,
        dresses: (json["dresses"] as List<dynamic>).map((e) => HeritageDress.fromJson(e as Map<String, dynamic>)).toList(),
      );

  Map<String, dynamic> toJson() => <String, dynamic>{
        "country": country,
        "dresses": dresses.map((e) => e.toJson()).toList(),
      };
}

class HeritageDress {
  const HeritageDress({
    required this.howToWear,
    required this.key,
    required this.name,
    required this.occasions,
    required this.origin,
    required this.sources,
  });

  /// JSON `how_to_wear`.
  final HeritageText howToWear;
  /// JSON `key`.
  final String key;
  /// JSON `name`.
  final HeritageText name;
  /// JSON `occasions`.
  final HeritageText occasions;
  /// JSON `origin`.
  final HeritageText origin;
  /// JSON `sources`.
  final List<HeritageSource> sources;

  factory HeritageDress.fromJson(Map<String, dynamic> json) => HeritageDress(
        howToWear: HeritageText.fromJson(json["how_to_wear"] as Map<String, dynamic>),
        key: json["key"] as String,
        name: HeritageText.fromJson(json["name"] as Map<String, dynamic>),
        occasions: HeritageText.fromJson(json["occasions"] as Map<String, dynamic>),
        origin: HeritageText.fromJson(json["origin"] as Map<String, dynamic>),
        sources: (json["sources"] as List<dynamic>).map((e) => HeritageSource.fromJson(e as Map<String, dynamic>)).toList(),
      );

  Map<String, dynamic> toJson() => <String, dynamic>{
        "how_to_wear": howToWear.toJson(),
        "key": key,
        "name": name.toJson(),
        "occasions": occasions.toJson(),
        "origin": origin.toJson(),
        "sources": sources.map((e) => e.toJson()).toList(),
      };
}

class HeritageIndexOut {
  const HeritageIndexOut({
    required this.countries,
    required this.version,
  });

  /// JSON `countries`.
  final List<HeritageSummaryOut> countries;
  /// JSON `version`.
  final String version;

  factory HeritageIndexOut.fromJson(Map<String, dynamic> json) => HeritageIndexOut(
        countries: (json["countries"] as List<dynamic>).map((e) => HeritageSummaryOut.fromJson(e as Map<String, dynamic>)).toList(),
        version: json["version"] as String,
      );

  Map<String, dynamic> toJson() => <String, dynamic>{
        "countries": countries.map((e) => e.toJson()).toList(),
        "version": version,
      };
}

class HeritageNameOut {
  const HeritageNameOut({
    required this.key,
    required this.name,
  });

  /// JSON `key`.
  final String key;
  /// JSON `name`.
  final HeritageText name;

  factory HeritageNameOut.fromJson(Map<String, dynamic> json) => HeritageNameOut(
        key: json["key"] as String,
        name: HeritageText.fromJson(json["name"] as Map<String, dynamic>),
      );

  Map<String, dynamic> toJson() => <String, dynamic>{
        "key": key,
        "name": name.toJson(),
      };
}

class HeritageSource {
  const HeritageSource({
    required this.title,
    required this.url,
  });

  /// JSON `title`.
  final String title;
  /// JSON `url`.
  final String url;

  factory HeritageSource.fromJson(Map<String, dynamic> json) => HeritageSource(
        title: json["title"] as String,
        url: json["url"] as String,
      );

  Map<String, dynamic> toJson() => <String, dynamic>{
        "title": title,
        "url": url,
      };
}

/// A country in the list (H1): its code, which the apps name and sort in the reader's language, and the names of its dresses.
class HeritageSummaryOut {
  const HeritageSummaryOut({
    required this.country,
    required this.dresses,
  });

  /// JSON `country`.
  final String country;
  /// JSON `dresses`.
  final List<HeritageNameOut> dresses;

  factory HeritageSummaryOut.fromJson(Map<String, dynamic> json) => HeritageSummaryOut(
        country: json["country"] as String,
        dresses: (json["dresses"] as List<dynamic>).map((e) => HeritageNameOut.fromJson(e as Map<String, dynamic>)).toList(),
      );

  Map<String, dynamic> toJson() => <String, dynamic>{
        "country": country,
        "dresses": dresses.map((e) => e.toJson()).toList(),
      };
}

/// One text in both languages.
class HeritageText {
  const HeritageText({
    required this.ar,
    required this.en,
  });

  /// JSON `ar`.
  final String ar;
  /// JSON `en`.
  final String en;

  factory HeritageText.fromJson(Map<String, dynamic> json) => HeritageText(
        ar: json["ar"] as String,
        en: json["en"] as String,
      );

  Map<String, dynamic> toJson() => <String, dynamic>{
        "ar": ar,
        "en": en,
      };
}

class ItemIn {
  const ItemIn({
    required this.category,
    this.colorConfidence,
    this.colorConfirmed,
    this.currency,
    this.id,
    required this.name,
    this.primaryColor,
    this.purchaseDate,
    this.purchasePrice,
    this.secondaryColors,
    this.status,
  });

  /// JSON `category`.
  final String category;
  /// JSON `color_confidence`.
  final double? colorConfidence;
  /// JSON `color_confirmed`.
  final bool? colorConfirmed;
  /// JSON `currency`.
  final String? currency;
  /// JSON `id`.
  final String? id;
  /// JSON `name`.
  final String name;
  /// JSON `primary_color`.
  final String? primaryColor;
  /// JSON `purchase_date`.
  final String? purchaseDate;
  /// JSON `purchase_price`.
  final Object? purchasePrice;
  /// JSON `secondary_colors`.
  final List<String>? secondaryColors;
  /// JSON `status`.
  final String? status;

  factory ItemIn.fromJson(Map<String, dynamic> json) => ItemIn(
        category: json["category"] as String,
        colorConfidence: json["color_confidence"] == null ? null : (json["color_confidence"] as num).toDouble(),
        colorConfirmed: json["color_confirmed"] == null ? null : json["color_confirmed"] as bool,
        currency: json["currency"] == null ? null : json["currency"] as String,
        id: json["id"] == null ? null : json["id"] as String,
        name: json["name"] as String,
        primaryColor: json["primary_color"] == null ? null : json["primary_color"] as String,
        purchaseDate: json["purchase_date"] == null ? null : json["purchase_date"] as String,
        purchasePrice: json["purchase_price"] == null ? null : json["purchase_price"] as Object,
        secondaryColors: json["secondary_colors"] == null ? null : (json["secondary_colors"] as List<dynamic>).map((e) => e as String).toList(),
        status: json["status"] == null ? null : json["status"] as String,
      );

  Map<String, dynamic> toJson() => <String, dynamic>{
        "category": category,
        if (colorConfidence != null) "color_confidence": colorConfidence!,
        if (colorConfirmed != null) "color_confirmed": colorConfirmed!,
        if (currency != null) "currency": currency!,
        if (id != null) "id": id!,
        "name": name,
        if (primaryColor != null) "primary_color": primaryColor!,
        if (purchaseDate != null) "purchase_date": purchaseDate!,
        if (purchasePrice != null) "purchase_price": purchasePrice!,
        if (secondaryColors != null) "secondary_colors": secondaryColors!.map((e) => e).toList(),
        if (status != null) "status": status!,
      };
}

class ItemOut {
  const ItemOut({
    required this.addedAt,
    required this.category,
    required this.colorConfidence,
    required this.colorConfirmed,
    required this.costPerWear,
    this.coverThumbUrl,
    required this.currency,
    required this.id,
    required this.lastWornAt,
    required this.name,
    required this.primaryColor,
    required this.purchaseDate,
    required this.purchasePrice,
    required this.secondaryColors,
    required this.status,
    required this.updatedAt,
    required this.version,
    required this.wearCount,
  });

  /// JSON `added_at`.
  final DateTime addedAt;
  /// JSON `category`.
  final String category;
  /// JSON `color_confidence`.
  final double? colorConfidence;
  /// JSON `color_confirmed`.
  final bool colorConfirmed;
  /// JSON `cost_per_wear`.
  final String? costPerWear;
  /// JSON `cover_thumb_url`.
  final String? coverThumbUrl;
  /// JSON `currency`.
  final String? currency;
  /// JSON `id`.
  final String id;
  /// JSON `last_worn_at`.
  final String? lastWornAt;
  /// JSON `name`.
  final String name;
  /// JSON `primary_color`.
  final String? primaryColor;
  /// JSON `purchase_date`.
  final String? purchaseDate;
  /// JSON `purchase_price`.
  final String? purchasePrice;
  /// JSON `secondary_colors`.
  final List<String> secondaryColors;
  /// JSON `status`.
  final String status;
  /// JSON `updated_at`.
  final DateTime updatedAt;
  /// JSON `version`.
  final String version;
  /// JSON `wear_count`.
  final int wearCount;

  factory ItemOut.fromJson(Map<String, dynamic> json) => ItemOut(
        addedAt: DateTime.parse(json["added_at"] as String),
        category: json["category"] as String,
        colorConfidence: json["color_confidence"] == null ? null : (json["color_confidence"] as num).toDouble(),
        colorConfirmed: json["color_confirmed"] as bool,
        costPerWear: json["cost_per_wear"] == null ? null : json["cost_per_wear"] as String,
        coverThumbUrl: json["cover_thumb_url"] == null ? null : json["cover_thumb_url"] as String,
        currency: json["currency"] == null ? null : json["currency"] as String,
        id: json["id"] as String,
        lastWornAt: json["last_worn_at"] == null ? null : json["last_worn_at"] as String,
        name: json["name"] as String,
        primaryColor: json["primary_color"] == null ? null : json["primary_color"] as String,
        purchaseDate: json["purchase_date"] == null ? null : json["purchase_date"] as String,
        purchasePrice: json["purchase_price"] == null ? null : json["purchase_price"] as String,
        secondaryColors: (json["secondary_colors"] as List<dynamic>).map((e) => e as String).toList(),
        status: json["status"] as String,
        updatedAt: DateTime.parse(json["updated_at"] as String),
        version: json["version"] as String,
        wearCount: (json["wear_count"] as num).toInt(),
      );

  Map<String, dynamic> toJson() => <String, dynamic>{
        "added_at": addedAt.toIso8601String(),
        "category": category,
        if (colorConfidence != null) "color_confidence": colorConfidence!,
        "color_confirmed": colorConfirmed,
        if (costPerWear != null) "cost_per_wear": costPerWear!,
        if (coverThumbUrl != null) "cover_thumb_url": coverThumbUrl!,
        if (currency != null) "currency": currency!,
        "id": id,
        if (lastWornAt != null) "last_worn_at": lastWornAt!,
        "name": name,
        if (primaryColor != null) "primary_color": primaryColor!,
        if (purchaseDate != null) "purchase_date": purchaseDate!,
        if (purchasePrice != null) "purchase_price": purchasePrice!,
        "secondary_colors": secondaryColors.map((e) => e).toList(),
        "status": status,
        "updated_at": updatedAt.toIso8601String(),
        "version": version,
        "wear_count": wearCount,
      };
}

class ItemPatch {
  const ItemPatch({
    this.baseVersion,
    this.category,
    this.colorConfidence,
    this.colorConfirmed,
    this.currency,
    this.name,
    this.primaryColor,
    this.purchaseDate,
    this.purchasePrice,
    this.secondaryColors,
    this.status,
  });

  /// JSON `base_version`.
  final String? baseVersion;
  /// JSON `category`.
  final String? category;
  /// JSON `color_confidence`.
  final double? colorConfidence;
  /// JSON `color_confirmed`.
  final bool? colorConfirmed;
  /// JSON `currency`.
  final String? currency;
  /// JSON `name`.
  final String? name;
  /// JSON `primary_color`.
  final String? primaryColor;
  /// JSON `purchase_date`.
  final String? purchaseDate;
  /// JSON `purchase_price`.
  final Object? purchasePrice;
  /// JSON `secondary_colors`.
  final List<String>? secondaryColors;
  /// JSON `status`.
  final String? status;

  factory ItemPatch.fromJson(Map<String, dynamic> json) => ItemPatch(
        baseVersion: json["base_version"] == null ? null : json["base_version"] as String,
        category: json["category"] == null ? null : json["category"] as String,
        colorConfidence: json["color_confidence"] == null ? null : (json["color_confidence"] as num).toDouble(),
        colorConfirmed: json["color_confirmed"] == null ? null : json["color_confirmed"] as bool,
        currency: json["currency"] == null ? null : json["currency"] as String,
        name: json["name"] == null ? null : json["name"] as String,
        primaryColor: json["primary_color"] == null ? null : json["primary_color"] as String,
        purchaseDate: json["purchase_date"] == null ? null : json["purchase_date"] as String,
        purchasePrice: json["purchase_price"] == null ? null : json["purchase_price"] as Object,
        secondaryColors: json["secondary_colors"] == null ? null : (json["secondary_colors"] as List<dynamic>).map((e) => e as String).toList(),
        status: json["status"] == null ? null : json["status"] as String,
      );

  Map<String, dynamic> toJson() => <String, dynamic>{
        if (baseVersion != null) "base_version": baseVersion!,
        if (category != null) "category": category!,
        if (colorConfidence != null) "color_confidence": colorConfidence!,
        if (colorConfirmed != null) "color_confirmed": colorConfirmed!,
        if (currency != null) "currency": currency!,
        if (name != null) "name": name!,
        if (primaryColor != null) "primary_color": primaryColor!,
        if (purchaseDate != null) "purchase_date": purchaseDate!,
        if (purchasePrice != null) "purchase_price": purchasePrice!,
        if (secondaryColors != null) "secondary_colors": secondaryColors!.map((e) => e).toList(),
        if (status != null) "status": status!,
      };
}

/// The item after a PATCH, and the fields where it replaced another write's value.
class ItemPatchOut {
  const ItemPatchOut({
    required this.addedAt,
    required this.category,
    required this.colorConfidence,
    required this.colorConfirmed,
    this.conflicts,
    required this.costPerWear,
    this.coverThumbUrl,
    required this.currency,
    required this.id,
    required this.lastWornAt,
    required this.name,
    required this.primaryColor,
    required this.purchaseDate,
    required this.purchasePrice,
    required this.secondaryColors,
    required this.status,
    required this.updatedAt,
    required this.version,
    required this.wearCount,
  });

  /// JSON `added_at`.
  final DateTime addedAt;
  /// JSON `category`.
  final String category;
  /// JSON `color_confidence`.
  final double? colorConfidence;
  /// JSON `color_confirmed`.
  final bool colorConfirmed;
  /// JSON `conflicts`.
  final List<FieldConflict>? conflicts;
  /// JSON `cost_per_wear`.
  final String? costPerWear;
  /// JSON `cover_thumb_url`.
  final String? coverThumbUrl;
  /// JSON `currency`.
  final String? currency;
  /// JSON `id`.
  final String id;
  /// JSON `last_worn_at`.
  final String? lastWornAt;
  /// JSON `name`.
  final String name;
  /// JSON `primary_color`.
  final String? primaryColor;
  /// JSON `purchase_date`.
  final String? purchaseDate;
  /// JSON `purchase_price`.
  final String? purchasePrice;
  /// JSON `secondary_colors`.
  final List<String> secondaryColors;
  /// JSON `status`.
  final String status;
  /// JSON `updated_at`.
  final DateTime updatedAt;
  /// JSON `version`.
  final String version;
  /// JSON `wear_count`.
  final int wearCount;

  factory ItemPatchOut.fromJson(Map<String, dynamic> json) => ItemPatchOut(
        addedAt: DateTime.parse(json["added_at"] as String),
        category: json["category"] as String,
        colorConfidence: json["color_confidence"] == null ? null : (json["color_confidence"] as num).toDouble(),
        colorConfirmed: json["color_confirmed"] as bool,
        conflicts: json["conflicts"] == null ? null : (json["conflicts"] as List<dynamic>).map((e) => FieldConflict.fromJson(e as Map<String, dynamic>)).toList(),
        costPerWear: json["cost_per_wear"] == null ? null : json["cost_per_wear"] as String,
        coverThumbUrl: json["cover_thumb_url"] == null ? null : json["cover_thumb_url"] as String,
        currency: json["currency"] == null ? null : json["currency"] as String,
        id: json["id"] as String,
        lastWornAt: json["last_worn_at"] == null ? null : json["last_worn_at"] as String,
        name: json["name"] as String,
        primaryColor: json["primary_color"] == null ? null : json["primary_color"] as String,
        purchaseDate: json["purchase_date"] == null ? null : json["purchase_date"] as String,
        purchasePrice: json["purchase_price"] == null ? null : json["purchase_price"] as String,
        secondaryColors: (json["secondary_colors"] as List<dynamic>).map((e) => e as String).toList(),
        status: json["status"] as String,
        updatedAt: DateTime.parse(json["updated_at"] as String),
        version: json["version"] as String,
        wearCount: (json["wear_count"] as num).toInt(),
      );

  Map<String, dynamic> toJson() => <String, dynamic>{
        "added_at": addedAt.toIso8601String(),
        "category": category,
        if (colorConfidence != null) "color_confidence": colorConfidence!,
        "color_confirmed": colorConfirmed,
        if (conflicts != null) "conflicts": conflicts!.map((e) => e.toJson()).toList(),
        if (costPerWear != null) "cost_per_wear": costPerWear!,
        if (coverThumbUrl != null) "cover_thumb_url": coverThumbUrl!,
        if (currency != null) "currency": currency!,
        "id": id,
        if (lastWornAt != null) "last_worn_at": lastWornAt!,
        "name": name,
        if (primaryColor != null) "primary_color": primaryColor!,
        if (purchaseDate != null) "purchase_date": purchaseDate!,
        if (purchasePrice != null) "purchase_price": purchasePrice!,
        "secondary_colors": secondaryColors.map((e) => e).toList(),
        "status": status,
        "updated_at": updatedAt.toIso8601String(),
        "version": version,
        "wear_count": wearCount,
      };
}

/// A listing made from one of the person's wardrobe items (M5)
/// The price is in the seller's currency (M8).
class ListingIn {
  const ListingIn({
    required this.currency,
    this.description,
    required this.itemId,
    required this.kind,
    required this.price,
    this.size,
    required this.title,
  });

  /// JSON `currency`.
  final String currency;
  /// JSON `description`.
  final String? description;
  /// JSON `item_id`.
  final String itemId;
  /// JSON `kind`.
  final String kind;
  /// JSON `price`.
  final Object price;
  /// JSON `size`.
  final String? size;
  /// JSON `title`.
  final String title;

  factory ListingIn.fromJson(Map<String, dynamic> json) => ListingIn(
        currency: json["currency"] as String,
        description: json["description"] == null ? null : json["description"] as String,
        itemId: json["item_id"] as String,
        kind: json["kind"] as String,
        price: json["price"] as Object,
        size: json["size"] == null ? null : json["size"] as String,
        title: json["title"] as String,
      );

  Map<String, dynamic> toJson() => <String, dynamic>{
        "currency": currency,
        if (description != null) "description": description!,
        "item_id": itemId,
        "kind": kind,
        "price": price,
        if (size != null) "size": size!,
        "title": title,
      };
}

/// A listing
/// Others see only published (or reserved) listings, without anything about the seller but mine=false
/// On the seller's own listings (mine=true) item_id, review_status, reject_reason, auto_flagged and typed_type are filled; a reviewer sees them too.
class ListingOut {
  const ListingOut({
    this.autoFlagged,
    required this.colour,
    this.country,
    this.createdAt,
    required this.currency,
    required this.description,
    required this.id,
    this.itemId,
    required this.kind,
    required this.mine,
    required this.photos,
    required this.price,
    required this.publishedAt,
    this.rejectReason,
    this.reported,
    this.reserved,
    this.reviewStatus,
    this.sellerRating,
    this.sellerRatings,
    required this.size,
    required this.title,
    required this.type,
    this.typedType,
  });

  /// JSON `auto_flagged`.
  final bool? autoFlagged;
  /// JSON `colour`.
  final String? colour;
  /// JSON `country`.
  final String? country;
  /// JSON `created_at`.
  final DateTime? createdAt;
  /// JSON `currency`.
  final String currency;
  /// JSON `description`.
  final String? description;
  /// JSON `id`.
  final String id;
  /// JSON `item_id`.
  final String? itemId;
  /// JSON `kind`.
  final String kind;
  /// JSON `mine`.
  final bool mine;
  /// JSON `photos`.
  final List<ListingPhotoOut> photos;
  /// JSON `price`.
  final String price;
  /// JSON `published_at`.
  final DateTime? publishedAt;
  /// JSON `reject_reason`.
  final String? rejectReason;
  /// JSON `reported`.
  final bool? reported;
  /// JSON `reserved`.
  final bool? reserved;
  /// JSON `review_status`.
  final String? reviewStatus;
  /// JSON `seller_rating`.
  final String? sellerRating;
  /// JSON `seller_ratings`.
  final int? sellerRatings;
  /// JSON `size`.
  final String? size;
  /// JSON `title`.
  final String title;
  /// JSON `type`.
  final String type;
  /// JSON `typed_type`.
  final String? typedType;

  factory ListingOut.fromJson(Map<String, dynamic> json) => ListingOut(
        autoFlagged: json["auto_flagged"] == null ? null : json["auto_flagged"] as bool,
        colour: json["colour"] == null ? null : json["colour"] as String,
        country: json["country"] == null ? null : json["country"] as String,
        createdAt: json["created_at"] == null ? null : DateTime.parse(json["created_at"] as String),
        currency: json["currency"] as String,
        description: json["description"] == null ? null : json["description"] as String,
        id: json["id"] as String,
        itemId: json["item_id"] == null ? null : json["item_id"] as String,
        kind: json["kind"] as String,
        mine: json["mine"] as bool,
        photos: (json["photos"] as List<dynamic>).map((e) => ListingPhotoOut.fromJson(e as Map<String, dynamic>)).toList(),
        price: json["price"] as String,
        publishedAt: json["published_at"] == null ? null : DateTime.parse(json["published_at"] as String),
        rejectReason: json["reject_reason"] == null ? null : json["reject_reason"] as String,
        reported: json["reported"] == null ? null : json["reported"] as bool,
        reserved: json["reserved"] == null ? null : json["reserved"] as bool,
        reviewStatus: json["review_status"] == null ? null : json["review_status"] as String,
        sellerRating: json["seller_rating"] == null ? null : json["seller_rating"] as String,
        sellerRatings: json["seller_ratings"] == null ? null : (json["seller_ratings"] as num).toInt(),
        size: json["size"] == null ? null : json["size"] as String,
        title: json["title"] as String,
        type: json["type"] as String,
        typedType: json["typed_type"] == null ? null : json["typed_type"] as String,
      );

  Map<String, dynamic> toJson() => <String, dynamic>{
        if (autoFlagged != null) "auto_flagged": autoFlagged!,
        if (colour != null) "colour": colour!,
        if (country != null) "country": country!,
        if (createdAt != null) "created_at": createdAt!.toIso8601String(),
        "currency": currency,
        if (description != null) "description": description!,
        "id": id,
        if (itemId != null) "item_id": itemId!,
        "kind": kind,
        "mine": mine,
        "photos": photos.map((e) => e.toJson()).toList(),
        "price": price,
        if (publishedAt != null) "published_at": publishedAt!.toIso8601String(),
        if (rejectReason != null) "reject_reason": rejectReason!,
        if (reported != null) "reported": reported!,
        if (reserved != null) "reserved": reserved!,
        if (reviewStatus != null) "review_status": reviewStatus!,
        if (sellerRating != null) "seller_rating": sellerRating!,
        if (sellerRatings != null) "seller_ratings": sellerRatings!,
        if (size != null) "size": size!,
        "title": title,
        "type": type,
        if (typedType != null) "typed_type": typedType!,
      };
}

class ListingPhotoOut {
  const ListingPhotoOut({
    required this.thumbUrl,
    required this.url,
  });

  /// JSON `thumb_url`.
  final String thumbUrl;
  /// JSON `url`.
  final String url;

  factory ListingPhotoOut.fromJson(Map<String, dynamic> json) => ListingPhotoOut(
        thumbUrl: json["thumb_url"] as String,
        url: json["url"] as String,
      );

  Map<String, dynamic> toJson() => <String, dynamic>{
        "thumb_url": thumbUrl,
        "url": url,
      };
}

class LoginIn {
  const LoginIn({
    required this.email,
    required this.password,
  });

  /// JSON `email`.
  final String email;
  /// JSON `password`.
  final String password;

  factory LoginIn.fromJson(Map<String, dynamic> json) => LoginIn(
        email: json["email"] as String,
        password: json["password"] as String,
      );

  Map<String, dynamic> toJson() => <String, dynamic>{
        "email": email,
        "password": password,
      };
}

/// Whether the market is open, whether this account may review its listings, and its country.
class MarketStatusOut {
  const MarketStatusOut({
    this.country,
    required this.open,
    required this.reviewer,
  });

  /// JSON `country`.
  final String? country;
  /// JSON `open`.
  final bool open;
  /// JSON `reviewer`.
  final bool reviewer;

  factory MarketStatusOut.fromJson(Map<String, dynamic> json) => MarketStatusOut(
        country: json["country"] == null ? null : json["country"] as String,
        open: json["open"] as bool,
        reviewer: json["reviewer"] as bool,
      );

  Map<String, dynamic> toJson() => <String, dynamic>{
        if (country != null) "country": country!,
        "open": open,
        "reviewer": reviewer,
      };
}

class MessageIn {
  const MessageIn({
    required this.body,
  });

  /// JSON `body`.
  final String body;

  factory MessageIn.fromJson(Map<String, dynamic> json) => MessageIn(
        body: json["body"] as String,
      );

  Map<String, dynamic> toJson() => <String, dynamic>{
        "body": body,
      };
}

/// A message
/// mine says whether this person wrote it; nothing else about the sender is shown.
class MessageOut {
  const MessageOut({
    required this.body,
    required this.createdAt,
    required this.mine,
    required this.n,
  });

  /// JSON `body`.
  final String body;
  /// JSON `created_at`.
  final DateTime createdAt;
  /// JSON `mine`.
  final bool mine;
  /// JSON `n`.
  final int n;

  factory MessageOut.fromJson(Map<String, dynamic> json) => MessageOut(
        body: json["body"] as String,
        createdAt: DateTime.parse(json["created_at"] as String),
        mine: json["mine"] as bool,
        n: (json["n"] as num).toInt(),
      );

  Map<String, dynamic> toJson() => <String, dynamic>{
        "body": body,
        "created_at": createdAt.toIso8601String(),
        "mine": mine,
        "n": n,
      };
}

/// The buyer asks to buy a published listing (M6), with an optional note for the seller
/// Payment and handover are agreed between them, outside the app.
class OrderIn {
  const OrderIn({
    required this.listingId,
    this.note,
  });

  /// JSON `listing_id`.
  final String listingId;
  /// JSON `note`.
  final String? note;

  factory OrderIn.fromJson(Map<String, dynamic> json) => OrderIn(
        listingId: json["listing_id"] as String,
        note: json["note"] == null ? null : json["note"] as String,
      );

  Map<String, dynamic> toJson() => <String, dynamic>{
        "listing_id": listingId,
        if (note != null) "note": note!,
      };
}

/// An order as one side sees it
/// role is this person's side; nothing about the other is shown
/// title, price and currency are the listing's when the order was made
/// listing_id is empty once the listing is gone
/// cancelled_by says which side cancelled a cancelled order.
class OrderOut {
  const OrderOut({
    required this.cancelledBy,
    required this.createdAt,
    required this.currency,
    required this.id,
    required this.listingId,
    required this.note,
    required this.price,
    this.rating,
    required this.role,
    required this.status,
    required this.title,
    required this.updatedAt,
  });

  /// JSON `cancelled_by`.
  final String? cancelledBy;
  /// JSON `created_at`.
  final DateTime createdAt;
  /// JSON `currency`.
  final String currency;
  /// JSON `id`.
  final String id;
  /// JSON `listing_id`.
  final String? listingId;
  /// JSON `note`.
  final String? note;
  /// JSON `price`.
  final String price;
  /// JSON `rating`.
  final RatingOut? rating;
  /// JSON `role`.
  final String role;
  /// JSON `status`.
  final String status;
  /// JSON `title`.
  final String title;
  /// JSON `updated_at`.
  final DateTime updatedAt;

  factory OrderOut.fromJson(Map<String, dynamic> json) => OrderOut(
        cancelledBy: json["cancelled_by"] == null ? null : json["cancelled_by"] as String,
        createdAt: DateTime.parse(json["created_at"] as String),
        currency: json["currency"] as String,
        id: json["id"] as String,
        listingId: json["listing_id"] == null ? null : json["listing_id"] as String,
        note: json["note"] == null ? null : json["note"] as String,
        price: json["price"] as String,
        rating: json["rating"] == null ? null : RatingOut.fromJson(json["rating"] as Map<String, dynamic>),
        role: json["role"] as String,
        status: json["status"] as String,
        title: json["title"] as String,
        updatedAt: DateTime.parse(json["updated_at"] as String),
      );

  Map<String, dynamic> toJson() => <String, dynamic>{
        if (cancelledBy != null) "cancelled_by": cancelledBy!,
        "created_at": createdAt.toIso8601String(),
        "currency": currency,
        "id": id,
        if (listingId != null) "listing_id": listingId!,
        if (note != null) "note": note!,
        "price": price,
        if (rating != null) "rating": rating!.toJson(),
        "role": role,
        "status": status,
        "title": title,
        "updated_at": updatedAt.toIso8601String(),
      };
}

/// An outfit's items, as the stylist suggested them, worn today (S4).
class OutfitIn {
  const OutfitIn({
    required this.itemIds,
  });

  /// JSON `item_ids`.
  final List<String> itemIds;

  factory OutfitIn.fromJson(Map<String, dynamic> json) => OutfitIn(
        itemIds: (json["item_ids"] as List<dynamic>).map((e) => e as String).toList(),
      );

  Map<String, dynamic> toJson() => <String, dynamic>{
        "item_ids": itemIds.map((e) => e).toList(),
      };
}

/// One suggested outfit
/// id names the outfit by its base pieces
/// missing lists what it lacks (feet, top, bottom); empty when it is complete from the person's wardrobe (S3).
class OutfitOut {
  const OutfitOut({
    required this.complete,
    required this.id,
    required this.items,
    required this.missing,
    required this.reasons,
  });

  /// JSON `complete`.
  final bool complete;
  /// JSON `id`.
  final String id;
  /// JSON `items`.
  final List<ItemOut> items;
  /// JSON `missing`.
  final List<String> missing;
  /// JSON `reasons`.
  final List<OutfitReason> reasons;

  factory OutfitOut.fromJson(Map<String, dynamic> json) => OutfitOut(
        complete: json["complete"] as bool,
        id: json["id"] as String,
        items: (json["items"] as List<dynamic>).map((e) => ItemOut.fromJson(e as Map<String, dynamic>)).toList(),
        missing: (json["missing"] as List<dynamic>).map((e) => e as String).toList(),
        reasons: (json["reasons"] as List<dynamic>).map((e) => OutfitReason.fromJson(e as Map<String, dynamic>)).toList(),
      );

  Map<String, dynamic> toJson() => <String, dynamic>{
        "complete": complete,
        "id": id,
        "items": items.map((e) => e.toJson()).toList(),
        "missing": missing.map((e) => e).toList(),
        "reasons": reasons.map((e) => e.toJson()).toList(),
      };
}

/// Why the stylist chose an outfit (PRD S9)
/// code: occasion (with occasion), one_colour or same_colour (with colour, a palette key), neutrals, not_worn_lately (with item_id and days)
/// The screens word them; none is the weather, which the stylist does not know.
class OutfitReason {
  const OutfitReason({
    required this.code,
    this.colour,
    this.days,
    this.itemId,
    this.occasion,
  });

  /// JSON `code`.
  final String code;
  /// JSON `colour`.
  final String? colour;
  /// JSON `days`.
  final int? days;
  /// JSON `item_id`.
  final String? itemId;
  /// JSON `occasion`.
  final String? occasion;

  factory OutfitReason.fromJson(Map<String, dynamic> json) => OutfitReason(
        code: json["code"] as String,
        colour: json["colour"] == null ? null : json["colour"] as String,
        days: json["days"] == null ? null : (json["days"] as num).toInt(),
        itemId: json["item_id"] == null ? null : json["item_id"] as String,
        occasion: json["occasion"] == null ? null : json["occasion"] as String,
      );

  Map<String, dynamic> toJson() => <String, dynamic>{
        "code": code,
        if (colour != null) "colour": colour!,
        if (days != null) "days": days!,
        if (itemId != null) "item_id": itemId!,
        if (occasion != null) "occasion": occasion!,
      };
}

/// Today's outfits for an occasion (PRD S1, S2)
/// left_out counts available items whose type is not on the quick-pick list, which the stylist cannot place.
class OutfitsOut {
  const OutfitsOut({
    required this.day,
    required this.leftOut,
    required this.occasion,
    required this.outfits,
  });

  /// JSON `day`.
  final String day;
  /// JSON `left_out`.
  final int leftOut;
  /// JSON `occasion`.
  final String occasion;
  /// JSON `outfits`.
  final List<OutfitOut> outfits;

  factory OutfitsOut.fromJson(Map<String, dynamic> json) => OutfitsOut(
        day: json["day"] as String,
        leftOut: (json["left_out"] as num).toInt(),
        occasion: json["occasion"] as String,
        outfits: (json["outfits"] as List<dynamic>).map((e) => OutfitOut.fromJson(e as Map<String, dynamic>)).toList(),
      );

  Map<String, dynamic> toJson() => <String, dynamic>{
        "day": day,
        "left_out": leftOut,
        "occasion": occasion,
        "outfits": outfits.map((e) => e.toJson()).toList(),
      };
}

/// A suggestion only: the user confirms or corrects the colour before it is saved
/// Nothing about the photo is kept.
class PhotoAnalysisOut {
  const PhotoAnalysisOut({
    required this.colorConfidence,
    required this.colors,
    required this.itemSeparated,
    required this.quality,
  });

  /// JSON `color_confidence`.
  final double? colorConfidence;
  /// JSON `colors`.
  final List<SuggestedColor> colors;
  /// JSON `item_separated`.
  final bool itemSeparated;
  /// JSON `quality`.
  final List<String> quality;

  factory PhotoAnalysisOut.fromJson(Map<String, dynamic> json) => PhotoAnalysisOut(
        colorConfidence: json["color_confidence"] == null ? null : (json["color_confidence"] as num).toDouble(),
        colors: (json["colors"] as List<dynamic>).map((e) => SuggestedColor.fromJson(e as Map<String, dynamic>)).toList(),
        itemSeparated: json["item_separated"] as bool,
        quality: (json["quality"] as List<dynamic>).map((e) => e as String).toList(),
      );

  Map<String, dynamic> toJson() => <String, dynamic>{
        if (colorConfidence != null) "color_confidence": colorConfidence!,
        "colors": colors.map((e) => e.toJson()).toList(),
        "item_separated": itemSeparated,
        "quality": quality.map((e) => e).toList(),
      };
}

class PhotoOut {
  const PhotoOut({
    required this.contentType,
    required this.createdAt,
    required this.height,
    required this.id,
    required this.sizeBytes,
    required this.thumbUrl,
    required this.url,
    required this.width,
  });

  /// JSON `content_type`.
  final String contentType;
  /// JSON `created_at`.
  final DateTime createdAt;
  /// JSON `height`.
  final int height;
  /// JSON `id`.
  final String id;
  /// JSON `size_bytes`.
  final int sizeBytes;
  /// JSON `thumb_url`.
  final String thumbUrl;
  /// JSON `url`.
  final String url;
  /// JSON `width`.
  final int width;

  factory PhotoOut.fromJson(Map<String, dynamic> json) => PhotoOut(
        contentType: json["content_type"] as String,
        createdAt: DateTime.parse(json["created_at"] as String),
        height: (json["height"] as num).toInt(),
        id: json["id"] as String,
        sizeBytes: (json["size_bytes"] as num).toInt(),
        thumbUrl: json["thumb_url"] as String,
        url: json["url"] as String,
        width: (json["width"] as num).toInt(),
      );

  Map<String, dynamic> toJson() => <String, dynamic>{
        "content_type": contentType,
        "created_at": createdAt.toIso8601String(),
        "height": height,
        "id": id,
        "size_bytes": sizeBytes,
        "thumb_url": thumbUrl,
        "url": url,
        "width": width,
      };
}

/// The profile and its version: send the version back as base_version with the next write.
class ProfileOut {
  const ProfileOut({
    this.bodyShape,
    this.faceShape,
    this.heightCm,
    this.usualSize,
    required this.version,
    this.weightKg,
  });

  /// JSON `body_shape`.
  final String? bodyShape;
  /// JSON `face_shape`.
  final String? faceShape;
  /// JSON `height_cm`.
  final double? heightCm;
  /// JSON `usual_size`.
  final String? usualSize;
  /// JSON `version`.
  final String version;
  /// JSON `weight_kg`.
  final double? weightKg;

  factory ProfileOut.fromJson(Map<String, dynamic> json) => ProfileOut(
        bodyShape: json["body_shape"] == null ? null : json["body_shape"] as String,
        faceShape: json["face_shape"] == null ? null : json["face_shape"] as String,
        heightCm: json["height_cm"] == null ? null : (json["height_cm"] as num).toDouble(),
        usualSize: json["usual_size"] == null ? null : json["usual_size"] as String,
        version: json["version"] as String,
        weightKg: json["weight_kg"] == null ? null : (json["weight_kg"] as num).toDouble(),
      );

  Map<String, dynamic> toJson() => <String, dynamic>{
        if (bodyShape != null) "body_shape": bodyShape!,
        if (faceShape != null) "face_shape": faceShape!,
        if (heightCm != null) "height_cm": heightCm!,
        if (usualSize != null) "usual_size": usualSize!,
        "version": version,
        if (weightKg != null) "weight_kg": weightKg!,
      };
}

/// A whole profile: every field not sent is cleared (the write replaces the profile, which the profile deletion relies on), and the version it was based on.
class ProfileWrite {
  const ProfileWrite({
    required this.baseVersion,
    this.bodyShape,
    this.faceShape,
    this.heightCm,
    this.usualSize,
    this.weightKg,
  });

  /// JSON `base_version`.
  final String baseVersion;
  /// JSON `body_shape`.
  final String? bodyShape;
  /// JSON `face_shape`.
  final String? faceShape;
  /// JSON `height_cm`.
  final double? heightCm;
  /// JSON `usual_size`.
  final String? usualSize;
  /// JSON `weight_kg`.
  final double? weightKg;

  factory ProfileWrite.fromJson(Map<String, dynamic> json) => ProfileWrite(
        baseVersion: json["base_version"] as String,
        bodyShape: json["body_shape"] == null ? null : json["body_shape"] as String,
        faceShape: json["face_shape"] == null ? null : json["face_shape"] as String,
        heightCm: json["height_cm"] == null ? null : (json["height_cm"] as num).toDouble(),
        usualSize: json["usual_size"] == null ? null : json["usual_size"] as String,
        weightKg: json["weight_kg"] == null ? null : (json["weight_kg"] as num).toDouble(),
      );

  Map<String, dynamic> toJson() => <String, dynamic>{
        "base_version": baseVersion,
        if (bodyShape != null) "body_shape": bodyShape!,
        if (faceShape != null) "face_shape": faceShape!,
        if (heightCm != null) "height_cm": heightCm!,
        if (usualSize != null) "usual_size": usualSize!,
        if (weightKg != null) "weight_kg": weightKg!,
      };
}

/// The buyer rates the seller after a completed order (M7): 1 to 5 stars, optional comment.
class RatingIn {
  const RatingIn({
    this.comment,
    required this.stars,
  });

  /// JSON `comment`.
  final String? comment;
  /// JSON `stars`.
  final int stars;

  factory RatingIn.fromJson(Map<String, dynamic> json) => RatingIn(
        comment: json["comment"] == null ? null : json["comment"] as String,
        stars: (json["stars"] as num).toInt(),
      );

  Map<String, dynamic> toJson() => <String, dynamic>{
        if (comment != null) "comment": comment!,
        "stars": stars,
      };
}

class RatingOut {
  const RatingOut({
    required this.comment,
    required this.createdAt,
    required this.stars,
    required this.updatedAt,
  });

  /// JSON `comment`.
  final String? comment;
  /// JSON `created_at`.
  final DateTime createdAt;
  /// JSON `stars`.
  final int stars;
  /// JSON `updated_at`.
  final DateTime updatedAt;

  factory RatingOut.fromJson(Map<String, dynamic> json) => RatingOut(
        comment: json["comment"] == null ? null : json["comment"] as String,
        createdAt: DateTime.parse(json["created_at"] as String),
        stars: (json["stars"] as num).toInt(),
        updatedAt: DateTime.parse(json["updated_at"] as String),
      );

  Map<String, dynamic> toJson() => <String, dynamic>{
        if (comment != null) "comment": comment!,
        "created_at": createdAt.toIso8601String(),
        "stars": stars,
        "updated_at": updatedAt.toIso8601String(),
      };
}

/// Everything up to this message number has been read.
class ReadIn {
  const ReadIn({
    required this.upTo,
  });

  /// JSON `up_to`.
  final int upTo;

  factory ReadIn.fromJson(Map<String, dynamic> json) => ReadIn(
        upTo: (json["up_to"] as num).toInt(),
      );

  Map<String, dynamic> toJson() => <String, dynamic>{
        "up_to": upTo,
      };
}

class RefreshIn {
  const RefreshIn({
    required this.refreshToken,
  });

  /// JSON `refresh_token`.
  final String refreshToken;

  factory RefreshIn.fromJson(Map<String, dynamic> json) => RefreshIn(
        refreshToken: json["refresh_token"] as String,
      );

  Map<String, dynamic> toJson() => <String, dynamic>{
        "refresh_token": refreshToken,
      };
}

class RegisterIn {
  const RegisterIn({
    required this.email,
    this.locale,
    required this.password,
    this.timezone,
  });

  /// JSON `email`.
  final String email;
  /// JSON `locale`.
  final String? locale;
  /// JSON `password`.
  final String password;
  /// JSON `timezone`.
  final String? timezone;

  factory RegisterIn.fromJson(Map<String, dynamic> json) => RegisterIn(
        email: json["email"] as String,
        locale: json["locale"] == null ? null : json["locale"] as String,
        password: json["password"] as String,
        timezone: json["timezone"] == null ? null : json["timezone"] as String,
      );

  Map<String, dynamic> toJson() => <String, dynamic>{
        "email": email,
        if (locale != null) "locale": locale!,
        "password": password,
        if (timezone != null) "timezone": timezone!,
      };
}

/// A reviewer's decision on a report: dismiss it, or remove the listing with a reason the seller sees.
class ReportDecisionIn {
  const ReportDecisionIn({
    this.reason,
    required this.result,
  });

  /// JSON `reason`.
  final String? reason;
  /// JSON `result`.
  final String result;

  factory ReportDecisionIn.fromJson(Map<String, dynamic> json) => ReportDecisionIn(
        reason: json["reason"] == null ? null : json["reason"] as String,
        result: json["result"] as String,
      );

  Map<String, dynamic> toJson() => <String, dynamic>{
        if (reason != null) "reason": reason!,
        "result": result,
      };
}

/// A report on a listing (M7, X1): a reason from the list, and optional details.
class ReportIn {
  const ReportIn({
    this.details,
    required this.reason,
  });

  /// JSON `details`.
  final String? details;
  /// JSON `reason`.
  final String reason;

  factory ReportIn.fromJson(Map<String, dynamic> json) => ReportIn(
        details: json["details"] == null ? null : json["details"] as String,
        reason: json["reason"] as String,
      );

  Map<String, dynamic> toJson() => <String, dynamic>{
        if (details != null) "details": details!,
        "reason": reason,
      };
}

/// A report as its reporter sees it.
class ReportOut {
  const ReportOut({
    required this.createdAt,
    required this.details,
    required this.id,
    required this.listingId,
    required this.reason,
    required this.status,
  });

  /// JSON `created_at`.
  final DateTime createdAt;
  /// JSON `details`.
  final String? details;
  /// JSON `id`.
  final String id;
  /// JSON `listing_id`.
  final String listingId;
  /// JSON `reason`.
  final String reason;
  /// JSON `status`.
  final String status;

  factory ReportOut.fromJson(Map<String, dynamic> json) => ReportOut(
        createdAt: DateTime.parse(json["created_at"] as String),
        details: json["details"] == null ? null : json["details"] as String,
        id: json["id"] as String,
        listingId: json["listing_id"] as String,
        reason: json["reason"] as String,
        status: json["status"] as String,
      );

  Map<String, dynamic> toJson() => <String, dynamic>{
        "created_at": createdAt.toIso8601String(),
        if (details != null) "details": details!,
        "id": id,
        "listing_id": listingId,
        "reason": reason,
        "status": status,
      };
}

/// An open report for a reviewer, with the listing in full
/// Nothing about the reporter.
class ReportReviewOut {
  const ReportReviewOut({
    required this.createdAt,
    required this.details,
    required this.id,
    required this.listing,
    required this.listingId,
    required this.reason,
    required this.status,
  });

  /// JSON `created_at`.
  final DateTime createdAt;
  /// JSON `details`.
  final String? details;
  /// JSON `id`.
  final String id;
  /// JSON `listing`.
  final ListingOut listing;
  /// JSON `listing_id`.
  final String listingId;
  /// JSON `reason`.
  final String reason;
  /// JSON `status`.
  final String status;

  factory ReportReviewOut.fromJson(Map<String, dynamic> json) => ReportReviewOut(
        createdAt: DateTime.parse(json["created_at"] as String),
        details: json["details"] == null ? null : json["details"] as String,
        id: json["id"] as String,
        listing: ListingOut.fromJson(json["listing"] as Map<String, dynamic>),
        listingId: json["listing_id"] as String,
        reason: json["reason"] as String,
        status: json["status"] as String,
      );

  Map<String, dynamic> toJson() => <String, dynamic>{
        "created_at": createdAt.toIso8601String(),
        if (details != null) "details": details!,
        "id": id,
        "listing": listing.toJson(),
        "listing_id": listingId,
        "reason": reason,
        "status": status,
      };
}

class ResetPasswordIn {
  const ResetPasswordIn({
    required this.newPassword,
    required this.token,
  });

  /// JSON `new_password`.
  final String newPassword;
  /// JSON `token`.
  final String token;

  factory ResetPasswordIn.fromJson(Map<String, dynamic> json) => ResetPasswordIn(
        newPassword: json["new_password"] as String,
        token: json["token"] as String,
      );

  Map<String, dynamic> toJson() => <String, dynamic>{
        "new_password": newPassword,
        "token": token,
      };
}

/// A reviewer's content review (M3, step 3), or of a design (H3; notice #219)
/// A rejection says why; the seller or the designer sees it.
class ReviewIn {
  const ReviewIn({
    this.reason,
    required this.result,
  });

  /// JSON `reason`.
  final String? reason;
  /// JSON `result`.
  final String result;

  factory ReviewIn.fromJson(Map<String, dynamic> json) => ReviewIn(
        reason: json["reason"] == null ? null : json["reason"] as String,
        result: json["result"] as String,
      );

  Map<String, dynamic> toJson() => <String, dynamic>{
        if (reason != null) "reason": reason!,
        "result": result,
      };
}

/// The account's settings and their version ("<generation>.<counter>"; decision D-Q4).
class SettingsOut {
  const SettingsOut({
    this.country,
    required this.locale,
    required this.timezone,
    this.unwornDays,
    required this.version,
  });

  /// JSON `country`.
  final String? country;
  /// JSON `locale`.
  final String locale;
  /// JSON `timezone`.
  final String timezone;
  /// JSON `unworn_days`.
  final int? unwornDays;
  /// JSON `version`.
  final String version;

  factory SettingsOut.fromJson(Map<String, dynamic> json) => SettingsOut(
        country: json["country"] == null ? null : json["country"] as String,
        locale: json["locale"] as String,
        timezone: json["timezone"] as String,
        unwornDays: json["unworn_days"] == null ? null : (json["unworn_days"] as num).toInt(),
        version: json["version"] as String,
      );

  Map<String, dynamic> toJson() => <String, dynamic>{
        if (country != null) "country": country!,
        "locale": locale,
        "timezone": timezone,
        if (unwornDays != null) "unworn_days": unwornDays!,
        "version": version,
      };
}

class SettingsPatch {
  const SettingsPatch({
    this.baseVersion,
    this.country,
    this.locale,
    this.timezone,
    this.unwornDays,
  });

  /// JSON `base_version`.
  final String? baseVersion;
  /// JSON `country`.
  final String? country;
  /// JSON `locale`.
  final String? locale;
  /// JSON `timezone`.
  final String? timezone;
  /// JSON `unworn_days`.
  final int? unwornDays;

  factory SettingsPatch.fromJson(Map<String, dynamic> json) => SettingsPatch(
        baseVersion: json["base_version"] == null ? null : json["base_version"] as String,
        country: json["country"] == null ? null : json["country"] as String,
        locale: json["locale"] == null ? null : json["locale"] as String,
        timezone: json["timezone"] == null ? null : json["timezone"] as String,
        unwornDays: json["unworn_days"] == null ? null : (json["unworn_days"] as num).toInt(),
      );

  Map<String, dynamic> toJson() => <String, dynamic>{
        if (baseVersion != null) "base_version": baseVersion!,
        if (country != null) "country": country!,
        if (locale != null) "locale": locale!,
        if (timezone != null) "timezone": timezone!,
        if (unwornDays != null) "unworn_days": unwornDays!,
      };
}

class SettingsPatchOut {
  const SettingsPatchOut({
    this.conflicts,
    this.country,
    required this.locale,
    required this.timezone,
    this.unwornDays,
    required this.version,
  });

  /// JSON `conflicts`.
  final List<FieldConflict>? conflicts;
  /// JSON `country`.
  final String? country;
  /// JSON `locale`.
  final String locale;
  /// JSON `timezone`.
  final String timezone;
  /// JSON `unworn_days`.
  final int? unwornDays;
  /// JSON `version`.
  final String version;

  factory SettingsPatchOut.fromJson(Map<String, dynamic> json) => SettingsPatchOut(
        conflicts: json["conflicts"] == null ? null : (json["conflicts"] as List<dynamic>).map((e) => FieldConflict.fromJson(e as Map<String, dynamic>)).toList(),
        country: json["country"] == null ? null : json["country"] as String,
        locale: json["locale"] as String,
        timezone: json["timezone"] as String,
        unwornDays: json["unworn_days"] == null ? null : (json["unworn_days"] as num).toInt(),
        version: json["version"] as String,
      );

  Map<String, dynamic> toJson() => <String, dynamic>{
        if (conflicts != null) "conflicts": conflicts!.map((e) => e.toJson()).toList(),
        if (country != null) "country": country!,
        "locale": locale,
        "timezone": timezone,
        if (unwornDays != null) "unworn_days": unwornDays!,
        "version": version,
      };
}

/// One colour the photo reading found on the item (phase 2, W4).
class SuggestedColor {
  const SuggestedColor({
    required this.key,
    required this.nameAr,
    required this.nameEn,
    required this.share,
  });

  /// JSON `key`.
  final String key;
  /// JSON `name_ar`.
  final String nameAr;
  /// JSON `name_en`.
  final String nameEn;
  /// JSON `share`.
  final double share;

  factory SuggestedColor.fromJson(Map<String, dynamic> json) => SuggestedColor(
        key: json["key"] as String,
        nameAr: json["name_ar"] as String,
        nameEn: json["name_en"] as String,
        share: (json["share"] as num).toDouble(),
      );

  Map<String, dynamic> toJson() => <String, dynamic>{
        "key": key,
        "name_ar": nameAr,
        "name_en": nameEn,
        "share": share,
      };
}

/// One changed row in its current state, at the change number it last took
/// Exactly one of item, photo, wear, deleted and settings is set, as `type` says
/// A full sync (no cursor) always carries the settings, even if they never changed (seq 0).
class SyncChange {
  const SyncChange({
    this.deleted,
    this.item,
    this.photo,
    required this.seq,
    this.settings,
    required this.type,
    this.wear,
  });

  /// JSON `deleted`.
  final SyncDeleted? deleted;
  /// JSON `item`.
  final ItemOut? item;
  /// JSON `photo`.
  final SyncPhoto? photo;
  /// JSON `seq`.
  final int seq;
  /// JSON `settings`.
  final SettingsOut? settings;
  /// JSON `type`.
  final String type;
  /// JSON `wear`.
  final SyncWear? wear;

  factory SyncChange.fromJson(Map<String, dynamic> json) => SyncChange(
        deleted: json["deleted"] == null ? null : SyncDeleted.fromJson(json["deleted"] as Map<String, dynamic>),
        item: json["item"] == null ? null : ItemOut.fromJson(json["item"] as Map<String, dynamic>),
        photo: json["photo"] == null ? null : SyncPhoto.fromJson(json["photo"] as Map<String, dynamic>),
        seq: (json["seq"] as num).toInt(),
        settings: json["settings"] == null ? null : SettingsOut.fromJson(json["settings"] as Map<String, dynamic>),
        type: json["type"] as String,
        wear: json["wear"] == null ? null : SyncWear.fromJson(json["wear"] as Map<String, dynamic>),
      );

  Map<String, dynamic> toJson() => <String, dynamic>{
        if (deleted != null) "deleted": deleted!.toJson(),
        if (item != null) "item": item!.toJson(),
        if (photo != null) "photo": photo!.toJson(),
        "seq": seq,
        if (settings != null) "settings": settings!.toJson(),
        "type": type,
        if (wear != null) "wear": wear!.toJson(),
      };
}

/// A deleted item (its photos and wear logs go with it on the device) or photo.
class SyncDeleted {
  const SyncDeleted({
    required this.entityId,
    required this.entityType,
  });

  /// JSON `entity_id`.
  final String entityId;
  /// JSON `entity_type`.
  final String entityType;

  factory SyncDeleted.fromJson(Map<String, dynamic> json) => SyncDeleted(
        entityId: json["entity_id"] as String,
        entityType: json["entity_type"] as String,
      );

  Map<String, dynamic> toJson() => <String, dynamic>{
        "entity_id": entityId,
        "entity_type": entityType,
      };
}

class SyncPage {
  const SyncPage({
    required this.changes,
    required this.hasMore,
    required this.nextCursor,
  });

  /// JSON `changes`.
  final List<SyncChange> changes;
  /// JSON `has_more`.
  final bool hasMore;
  /// JSON `next_cursor`.
  final String nextCursor;

  factory SyncPage.fromJson(Map<String, dynamic> json) => SyncPage(
        changes: (json["changes"] as List<dynamic>).map((e) => SyncChange.fromJson(e as Map<String, dynamic>)).toList(),
        hasMore: json["has_more"] as bool,
        nextCursor: json["next_cursor"] as String,
      );

  Map<String, dynamic> toJson() => <String, dynamic>{
        "changes": changes.map((e) => e.toJson()).toList(),
        "has_more": hasMore,
        "next_cursor": nextCursor,
      };
}

/// A photo's details for the sync: no links (they expire); ask for them when showing it.
class SyncPhoto {
  const SyncPhoto({
    required this.contentType,
    required this.createdAt,
    required this.height,
    required this.id,
    required this.itemId,
    required this.sizeBytes,
    required this.width,
  });

  /// JSON `content_type`.
  final String contentType;
  /// JSON `created_at`.
  final DateTime createdAt;
  /// JSON `height`.
  final int height;
  /// JSON `id`.
  final String id;
  /// JSON `item_id`.
  final String itemId;
  /// JSON `size_bytes`.
  final int sizeBytes;
  /// JSON `width`.
  final int width;

  factory SyncPhoto.fromJson(Map<String, dynamic> json) => SyncPhoto(
        contentType: json["content_type"] as String,
        createdAt: DateTime.parse(json["created_at"] as String),
        height: (json["height"] as num).toInt(),
        id: json["id"] as String,
        itemId: json["item_id"] as String,
        sizeBytes: (json["size_bytes"] as num).toInt(),
        width: (json["width"] as num).toInt(),
      );

  Map<String, dynamic> toJson() => <String, dynamic>{
        "content_type": contentType,
        "created_at": createdAt.toIso8601String(),
        "height": height,
        "id": id,
        "item_id": itemId,
        "size_bytes": sizeBytes,
        "width": width,
      };
}

class SyncWear {
  const SyncWear({
    required this.id,
    required this.itemId,
    required this.wornOn,
  });

  /// JSON `id`.
  final String id;
  /// JSON `item_id`.
  final String itemId;
  /// JSON `worn_on`.
  final String wornOn;

  factory SyncWear.fromJson(Map<String, dynamic> json) => SyncWear(
        id: json["id"] as String,
        itemId: json["item_id"] as String,
        wornOn: json["worn_on"] as String,
      );

  Map<String, dynamic> toJson() => <String, dynamic>{
        "id": id,
        "item_id": itemId,
        "worn_on": wornOn,
      };
}

class TokenOut {
  const TokenOut({
    required this.accessToken,
    required this.expiresIn,
    required this.refreshToken,
    this.tokenType,
  });

  /// JSON `access_token`.
  final String accessToken;
  /// JSON `expires_in`.
  final int expiresIn;
  /// JSON `refresh_token`.
  final String refreshToken;
  /// JSON `token_type`.
  final String? tokenType;

  factory TokenOut.fromJson(Map<String, dynamic> json) => TokenOut(
        accessToken: json["access_token"] as String,
        expiresIn: (json["expires_in"] as num).toInt(),
        refreshToken: json["refresh_token"] as String,
        tokenType: json["token_type"] == null ? null : json["token_type"] as String,
      );

  Map<String, dynamic> toJson() => <String, dynamic>{
        "access_token": accessToken,
        "expires_in": expiresIn,
        "refresh_token": refreshToken,
        if (tokenType != null) "token_type": tokenType!,
      };
}

/// Unread messages across every conversation, for a badge.
class UnreadOut {
  const UnreadOut({
    required this.unread,
  });

  /// JSON `unread`.
  final int unread;

  factory UnreadOut.fromJson(Map<String, dynamic> json) => UnreadOut(
        unread: (json["unread"] as num).toInt(),
      );

  Map<String, dynamic> toJson() => <String, dynamic>{
        "unread": unread,
      };
}

class UserOut {
  const UserOut({
    required this.accountType,
    this.country,
    required this.email,
    required this.id,
    required this.locale,
    required this.timezone,
    required this.unwornDays,
  });

  /// JSON `account_type`.
  final String accountType;
  /// JSON `country`.
  final String? country;
  /// JSON `email`.
  final String email;
  /// JSON `id`.
  final String id;
  /// JSON `locale`.
  final String locale;
  /// JSON `timezone`.
  final String timezone;
  /// JSON `unworn_days`.
  final int unwornDays;

  factory UserOut.fromJson(Map<String, dynamic> json) => UserOut(
        accountType: json["account_type"] as String,
        country: json["country"] == null ? null : json["country"] as String,
        email: json["email"] as String,
        id: json["id"] as String,
        locale: json["locale"] as String,
        timezone: json["timezone"] as String,
        unwornDays: (json["unworn_days"] as num).toInt(),
      );

  Map<String, dynamic> toJson() => <String, dynamic>{
        "account_type": accountType,
        if (country != null) "country": country!,
        "email": email,
        "id": id,
        "locale": locale,
        "timezone": timezone,
        "unworn_days": unwornDays,
      };
}

class ValidationError {
  const ValidationError({
    this.ctx,
    this.input,
    required this.loc,
    required this.msg,
    required this.type,
  });

  /// JSON `ctx`.
  final Map<String, dynamic>? ctx;
  /// JSON `input`.
  final Object? input;
  /// JSON `loc`.
  final List<Object> loc;
  /// JSON `msg`.
  final String msg;
  /// JSON `type`.
  final String type;

  factory ValidationError.fromJson(Map<String, dynamic> json) => ValidationError(
        ctx: json["ctx"] == null ? null : json["ctx"] as Map<String, dynamic>,
        input: json["input"] == null ? null : json["input"] as Object,
        loc: (json["loc"] as List<dynamic>).map((e) => e as Object).toList(),
        msg: json["msg"] as String,
        type: json["type"] as String,
      );

  Map<String, dynamic> toJson() => <String, dynamic>{
        if (ctx != null) "ctx": ctx!,
        if (input != null) "input": input!,
        "loc": loc.map((e) => e).toList(),
        "msg": msg,
        "type": type,
      };
}

class WearIn {
  const WearIn({
    this.wornOn,
  });

  /// JSON `worn_on`.
  final String? wornOn;

  factory WearIn.fromJson(Map<String, dynamic> json) => WearIn(
        wornOn: json["worn_on"] == null ? null : json["worn_on"] as String,
      );

  Map<String, dynamic> toJson() => <String, dynamic>{
        if (wornOn != null) "worn_on": wornOn!,
      };
}
