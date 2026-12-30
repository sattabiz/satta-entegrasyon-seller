using System.Globalization;
using System.Runtime.InteropServices;
using UnityObjects;

namespace LogoBridge;

/// <summary>
/// Logo satış siparişi (doSalesOrderSlip = ORFICHE TRCODE 1) oluşturur.
/// Yazılan alanlar: tarih, cari, sevkiyat adresi, durum (Sevkedilebilir), Özel Kod (SPECODE), Doküman İzleme No (DOCTRACKINGNR)
/// ve stok olmayan kalemler (kod, miktar, orijinal miktar, birim). Fiyat ve ödeme bilgisi muhasebe
/// tarafından sevkiyatta girilir.
/// </summary>
public static class SalesOrderWriter
{
    private const string SpecialCodeColumn = "SPECODE";
    private const string DocTrackingColumn = "DOCTRACKINGNR";
    /// <summary>Detaylar > Sevkiyat adresi kodu; Logo bunu carinin SHIPINFO kaydına (SHIPINFOREF) çevirir.</summary>
    private const string ShipAddressField = "SHIPLOC_CODE";
    /// <summary>Sipariş satırındaki "Orijinal Miktar" sütunu.</summary>
    private const string OriginalQuantityField = "ORG_QUANTITY";
    /// <summary>Sipariş durumu (ORFICHE.STATUS): 1 Öneri, 2 Sevkedilemez, 4 Sevkedilebilir. Yazılmazsa Logo Öneri açar.</summary>
    private const string OrderStatusField = "ORDER_STATUS";
    private const int OrderStatusShippable = 4;
    private const int LineTypeMaterial = 0;

    public static BridgeResult Create(LogoSession session, SalesOrder order)
    {
        Validate(order);
        dynamic data = session.App.NewDataObject(DataObjectType.doSalesOrderSlip);
        try
        {
            data.New();
            dynamic fields = data.DataFields;

            var date = DateTime.ParseExact(order.Date, "yyyy-MM-dd", CultureInfo.InvariantCulture);
            fields.FieldByName("NUMBER").Value = "~";                       // Logo numarayı kendisi verir
            fields.FieldByName("DATE").Value = date.ToString("dd.MM.yyyy", CultureInfo.InvariantCulture);
            fields.FieldByName("TIME").Value = PackTime(DateTime.Now);
            fields.FieldByName("ARP_CODE").Value = order.CustomerCode;
            if (!string.IsNullOrWhiteSpace(order.ShipAddressCode))          // adres cariye bağlı: cariden sonra
                SetRequired(fields, ShipAddressField, order.ShipAddressCode, $"Sevkiyat adresi '{order.ShipAddressCode}'", "LOGO_SHIP_ADDRESS_FAILED");

            SetRequired(fields, OrderStatusField, OrderStatusShippable, "Sipariş durumu (Sevkedilebilir)", "LOGO_ORDER_STATUS_FAILED");

            if (!string.IsNullOrWhiteSpace(order.SpecialCode))
                SetByDbColumn(fields, SpecialCodeColumn, order.SpecialCode);
            if (!string.IsNullOrWhiteSpace(order.DocTrackingNo))
                SetByDbColumn(fields, DocTrackingColumn, order.DocTrackingNo);

            dynamic lines = fields.FieldByName("TRANSACTIONS").Lines;
            for (var index = 0; index < order.Lines.Count; index++)
            {
                var source = order.Lines[index];
                lines.AppendLine();
                dynamic line = lines[index];
                line.FieldByName("TYPE").Value = LineTypeMaterial;
                line.FieldByName("MASTER_CODE").Value = source.Code;
                try { line.FillDefaults(); } catch { /* bazı sürümlerde yok */ }
                line.FieldByName("QUANTITY").Value = source.Quantity;
                if (!string.IsNullOrWhiteSpace(source.UnitCode))
                    line.FieldByName("UNIT_CODE").Value = source.UnitCode;
                // Miktarla aynı değer, sayı olarak (metin "1.000" 1 diye okunabilir); binlik ayracı Logo gösterir.
                SetRequired(line, OriginalQuantityField, source.Quantity, $"{index + 1}. kalemin orijinal miktarı", "LOGO_ORIGINAL_QUANTITY_FAILED");
            }

            if (!(bool)data.Post())
                throw new BridgeException("Logo satış siparişini kaydetmedi.", "LOGO_POST_FAILED", CollectErrors(session, data));

            var result = BridgeResult.Success($"Logo satış siparişi oluşturuldu (Satta {order.SattaOrderNo}).");
            result.LogicalRef = ReadLogicalRef(data, fields);
            result.FicheNo = Convert.ToString(ReadByDbColumn(fields, "FICHENO"), CultureInfo.InvariantCulture) ?? "";
            return result;
        }
        finally
        {
            try { Marshal.ReleaseComObject(data); } catch { /* yoksay */ }
        }
    }

    /// <summary>Alanı yazar; yazılamazsa sipariş kaydedilmeden anlaşılır bir hatayla durur.</summary>
    private static void SetRequired(dynamic fields, string field, object value, string what, string errorCode)
    {
        try
        {
            fields.FieldByName(field).Value = value;
        }
        catch (Exception ex)
        {
            throw new BridgeException(
                $"{what} Logo siparişine yazılamadı ({field} alanı).", errorCode, ex.Message);
        }
    }

    private static void Validate(SalesOrder order)
    {
        if (string.IsNullOrWhiteSpace(order.CustomerCode))
            throw new BridgeException("Cari kodu boş.", "ORDER_CUSTOMER_EMPTY");
        if (order.Lines.Count == 0)
            throw new BridgeException("Logo'ya gidecek kalem yok.", "ORDER_NO_LINES");
        if (order.Lines.Any(l => string.IsNullOrWhiteSpace(l.Code)))
            throw new BridgeException("Malzeme kodu boş olan kalem var.", "ORDER_LINE_CODE_EMPTY");
        if (order.Lines.Any(l => string.IsNullOrWhiteSpace(l.UnitCode)))
            throw new BridgeException("Birimi boş olan kalem var.", "ORDER_LINE_UNIT_EMPTY");
        if (!DateTime.TryParseExact(order.Date, "yyyy-MM-dd", CultureInfo.InvariantCulture, DateTimeStyles.None, out _))
            throw new BridgeException($"Sipariş tarihi geçersiz: '{order.Date}'.", "ORDER_DATE_INVALID");
    }

    /// <summary>
    /// Kaydedilen siparişin LOGICALREF'i. Önce alanlardan, olmazsa LObjects'in
    /// DataReference / InternalReference özelliklerinden okunur (buyer bridge'de de bu özellikler okunur).
    /// </summary>
    private static int ReadLogicalRef(dynamic data, dynamic fields)
    {
        var fromField = ToInt(ReadByDbColumn(fields, "LOGICALREF"));
        if (fromField > 0) return fromField;
        try { int value = ToInt(data.DataReference); if (value > 0) return value; } catch { /* sürümde yok */ }
        try { int value = ToInt(data.InternalReference); if (value > 0) return value; } catch { /* sürümde yok */ }
        return 0;
    }

    /// <summary>
    /// LObjects alanını Logo SQL sütun adıyla (DBFieldName) bulur ve yazar. Böylece
    /// "DOCTRACKINGNR -> LObjects alan adı" gibi sürüme bağlı eşlemeler tahmin edilmez.
    /// </summary>
    private static void SetByDbColumn(dynamic fields, string dbColumn, object value)
    {
        dynamic? field = FindByDbColumn(fields, dbColumn);
        if (field is null)
            throw new BridgeException(
                $"Logo sipariş nesnesinde '{dbColumn}' sütununa karşılık gelen alan bulunamadı.",
                "LOGO_FIELD_NOT_FOUND");
        field.Value = value;
    }

    private static object? ReadByDbColumn(dynamic fields, string dbColumn)
    {
        dynamic? field = FindByDbColumn(fields, dbColumn);
        try { return field?.Value; } catch { return null; }
    }

    private static dynamic? FindByDbColumn(dynamic fields, string dbColumn)
    {
        int count = fields.Count;
        for (var i = 0; i < count; i++)
        {
            dynamic field = fields[i];
            string name = Convert.ToString(field.DBFieldName, CultureInfo.InvariantCulture) ?? "";
            if (string.Equals(name, dbColumn, StringComparison.OrdinalIgnoreCase))
                return field;
        }
        return null;
    }

    private static string CollectErrors(LogoSession session, dynamic data)
    {
        var parts = new List<string>();
        try { parts.Add($"[{data.ErrorCode}] {data.ErrorDesc}"); } catch { }
        try { string db = data.DBErrorDesc; if (!string.IsNullOrWhiteSpace(db)) parts.Add("DB: " + db); } catch { }
        try
        {
            dynamic errors = data.ValidateErrors;
            int count = errors.Count;
            for (var i = 0; i < count; i++) parts.Add("Doğrulama: " + errors[i].Error);
        }
        catch { }
        try { string app = session.App.GetLastErrorString(); if (!string.IsNullOrWhiteSpace(app)) parts.Add("Uygulama: " + app); } catch { }
        return string.Join(" | ", parts.Where(p => !string.IsNullOrWhiteSpace(p)));
    }

    /// <summary>Logo'nun paketlenmiş saat biçimi (buyer'daki PackTime ile aynı).</summary>
    private static int PackTime(DateTime time) => time.Hour * 16777216 + time.Minute * 65536 + time.Second * 256;

    private static int ToInt(object? value)
    {
        try { return value is null ? 0 : Convert.ToInt32(value, CultureInfo.InvariantCulture); }
        catch { return 0; }
    }
}
