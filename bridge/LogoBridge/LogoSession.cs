using System.Runtime.InteropServices;
using UnityObjects;

namespace LogoBridge;

/// <summary>
/// Kullanıcının kendi Logo hesabıyla açılan LObjects oturumu.
/// Connect -> UserLogin -> CompanyLogin; Dispose'da sırasıyla çıkış yapılır.
/// Oturum sadece iş süresince açık kalır, Logo lisansı tutulmaz.
/// </summary>
public sealed class LogoSession : IDisposable
{
    private const string ProgId = "UnityObjects.UnityApplication";
    private bool _userLoggedIn;
    private bool _companyLoggedIn;

    public IUnityApplication App { get; }

    private LogoSession(IUnityApplication app) => App = app;

    public static LogoSession Open(Credentials credentials)
    {
        if (string.IsNullOrWhiteSpace(credentials.LogoUser))
            throw new BridgeException("Logo kullanıcı adı boş.", "LOGO_USER_EMPTY");

        var comType = Type.GetTypeFromProgID(ProgId, throwOnError: false)
            ?? throw new BridgeException(
                "Logo Objects (UnityObjects) bu bilgisayarda kayıtlı değil. LObjects kurulumunu kontrol edin.",
                "LOBJECTS_NOT_REGISTERED");

        var session = new LogoSession((IUnityApplication)Activator.CreateInstance(comType)!);
        try
        {
            if (!session.App.Connect())
                throw session.Error("Logo Objects bağlantısı (Connect) başarısız oldu.", "LOGO_CONNECT_FAILED");

            if (!session.App.UserLogin(credentials.LogoUser, credentials.LogoPassword))
                throw session.Error("Logo kullanıcı girişi başarısız. Kullanıcı adı veya parola hatalı olabilir.", "LOGO_USER_LOGIN_FAILED");
            session._userLoggedIn = true;

            // Buyer'daki bridge bu adımın sonucunu yok sayıyordu; burada başarısızlık işi durdurur.
            if (!session.App.CompanyLogin(credentials.FirmNo, credentials.PeriodNo))
                throw session.Error(
                    $"Logo firma girişi başarısız (firma {credentials.FirmNo}, dönem {credentials.PeriodNo}). " +
                    "Firma/dönem numarasını ve kullanıcının bu firmaya yetkisini kontrol edin.",
                    "LOGO_COMPANY_LOGIN_FAILED");
            session._companyLoggedIn = true;
            return session;
        }
        catch
        {
            session.Dispose();
            throw;
        }
    }

    public BridgeException Error(string message, string errorCode)
    {
        string logoError = "";
        try { logoError = App.GetLastErrorString() ?? ""; } catch { /* hata metni okunamadı */ }
        return new BridgeException(message, errorCode, logoError);
    }

    public void Dispose()
    {
        try { if (_companyLoggedIn) App.CompanyLogout(); } catch { /* yoksay */ }
        try { if (_userLoggedIn) App.UserLogout(); } catch { /* yoksay */ }
        try { ((dynamic)App).Disconnect(); } catch { /* bazı sürümlerde yok */ }
        try { Marshal.ReleaseComObject(App); } catch { /* yoksay */ }
    }
}
