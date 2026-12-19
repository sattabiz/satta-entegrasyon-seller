using System.Text;
using System.Text.Json;
using LogoBridge;

// Girdi stdin'den (şifre diske yazılmaz), çıktı stdout'a tek bir JSON nesnesi.
Console.InputEncoding = new UTF8Encoding(false);
Console.OutputEncoding = new UTF8Encoding(false);

BridgeResult result;
try
{
    var request = JsonSerializer.Deserialize<BridgeRequest>(Console.In.ReadToEnd())
        ?? throw new BridgeException("İstek boş.", "REQUEST_EMPTY");

    result = Run(request);
}
catch (BridgeException ex)
{
    result = BridgeResult.Failure(ex.Message, ex.ErrorCode, ex.LogoError);
}
catch (JsonException ex)
{
    result = BridgeResult.Failure($"İstek JSON'u okunamadı: {ex.Message}", "REQUEST_JSON_INVALID");
}
catch (Exception ex)
{
    result = BridgeResult.Failure($"Beklenmeyen hata: {ex.Message}", "UNHANDLED_EXCEPTION");
    result.Details["exception_type"] = ex.GetType().FullName ?? ex.GetType().Name;
}

Console.Out.Write(JsonSerializer.Serialize(result));
return result.IsSuccess ? 0 : 1;

static BridgeResult Run(BridgeRequest request)
{
    using var session = LogoSession.Open(request.Credentials);
    return request.Command switch
    {
        "test_connection" => BridgeResult.Success(
            $"Logo Objects girişi başarılı (firma {request.Credentials.FirmNo}, dönem {request.Credentials.PeriodNo})."),
        "create_sales_order" => SalesOrderWriter.Create(
            session, request.Order ?? throw new BridgeException("Sipariş bilgisi boş.", "ORDER_EMPTY")),
        _ => throw new BridgeException($"Bilinmeyen komut: '{request.Command}'.", "UNKNOWN_COMMAND"),
    };
}
