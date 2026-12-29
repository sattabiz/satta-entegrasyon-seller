using System.Text.Json.Serialization;

namespace LogoBridge;

/// <summary>Python'dan stdin ile gelen istek (app/integrations/logo/bridge.py ile aynı sözleşme).</summary>
public sealed class BridgeRequest
{
    [JsonPropertyName("command")] public string Command { get; set; } = "";
    [JsonPropertyName("credentials")] public Credentials Credentials { get; set; } = new();
    [JsonPropertyName("order")] public SalesOrder? Order { get; set; }
}

public sealed class Credentials
{
    [JsonPropertyName("logo_user")] public string LogoUser { get; set; } = "";
    [JsonPropertyName("logo_password")] public string LogoPassword { get; set; } = "";
    [JsonPropertyName("firm_no")] public int FirmNo { get; set; }
    [JsonPropertyName("period_no")] public int PeriodNo { get; set; }
}

public sealed class SalesOrder
{
    [JsonPropertyName("satta_order_no")] public string SattaOrderNo { get; set; } = "";
    [JsonPropertyName("customer_code")] public string CustomerCode { get; set; } = "";
    /// <summary>Satta sipariş tarihi, yyyy-MM-dd.</summary>
    [JsonPropertyName("date")] public string Date { get; set; } = "";
    /// <summary>ORFICHE.SPECODE (Özel Kod). PPM'de her siparişte "P".</summary>
    [JsonPropertyName("special_code")] public string SpecialCode { get; set; } = "";
    /// <summary>ORFICHE.DOCTRACKINGNR (Doküman İzleme No): kırmızı numaralar, girildiği gibi.</summary>
    [JsonPropertyName("doc_tracking_no")] public string DocTrackingNo { get; set; } = "";
    /// <summary>Carinin sevkiyat adresi kodu (SHIPINFO.CODE). Boşsa siparişe adres yazılmaz.</summary>
    [JsonPropertyName("ship_address_code")] public string ShipAddressCode { get; set; } = "";
    [JsonPropertyName("lines")] public List<SalesOrderLine> Lines { get; set; } = new();
}

public sealed class SalesOrderLine
{
    [JsonPropertyName("code")] public string Code { get; set; } = "";
    [JsonPropertyName("quantity")] public double Quantity { get; set; }
    [JsonPropertyName("unit_code")] public string UnitCode { get; set; } = "";
}

/// <summary>stdout'a yazılan sonuç.</summary>
public sealed class BridgeResult
{
    [JsonPropertyName("is_success")] public bool IsSuccess { get; set; }
    [JsonPropertyName("message")] public string Message { get; set; } = "";
    [JsonPropertyName("error_code")] public string ErrorCode { get; set; } = "";
    [JsonPropertyName("logical_ref")] public int LogicalRef { get; set; }
    [JsonPropertyName("fiche_no")] public string FicheNo { get; set; } = "";
    [JsonPropertyName("details")] public Dictionary<string, string> Details { get; set; } = new();

    public static BridgeResult Success(string message) => new() { IsSuccess = true, Message = message };

    public static BridgeResult Failure(string message, string errorCode, string logoError = "")
    {
        var result = new BridgeResult { Message = message, ErrorCode = errorCode };
        if (!string.IsNullOrWhiteSpace(logoError)) result.Details["logo_error"] = logoError;
        return result;
    }
}

/// <summary>Akışı kesen, kullanıcıya gösterilecek hata.</summary>
public sealed class BridgeException(string message, string errorCode, string logoError = "") : Exception(message)
{
    public string ErrorCode { get; } = errorCode;
    public string LogoError { get; } = logoError;
}
