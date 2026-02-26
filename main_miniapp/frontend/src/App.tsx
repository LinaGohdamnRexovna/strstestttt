import { useCallback, useEffect, useState } from "react"
import { api, type Profile, type Purchase, type StarPriceTier } from "./api"
import { type Lang, t } from "./i18n"
import "./index.css"

type Screen = "home" | "profile" | "purchases" | "buy" | "admin"
type BuyStep = 1 | 2 | 3 | 4

interface User {
  id: number
  username: string | null
  first_name: string
  last_name?: string
}

function getTelegramUser(): User | null {
  const u = window.Telegram?.WebApp?.initDataUnsafe?.user
  if (!u) return null
  return {
    id: u.id,
    username: u.username ?? null,
    first_name: u.first_name,
    last_name: u.last_name,
  }
}

function App(): React.ReactElement {
  const [lang, setLang] = useState<Lang>("ru")
  const [screen, setScreen] = useState<Screen>("home")
  const [user, setUser] = useState<User | null>(null)
  const [profile, setProfile] = useState<Profile | null>(null)
  const [purchases, setPurchases] = useState<Purchase[]>([])
  const [adminIds, setAdminIds] = useState<number[]>([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const tgUser = getTelegramUser()
  const isAdmin = user && adminIds.includes(user.id)

  useEffect(() => {
    window.Telegram?.WebApp?.ready()
    window.Telegram?.WebApp?.expand()
  }, [])

  useEffect(() => {
    if (tgUser) {
      setUser(tgUser)
      setLoading(true)
      api
        .getProfile(tgUser.id, tgUser.username, [tgUser.first_name, tgUser.last_name].filter(Boolean).join(" "))
        .then((p) => {
          setProfile(p)
          return api.getAdminIds()
        })
        .then((r) => setAdminIds(r.admin_ids))
        .catch((e) => setError(e.message))
        .finally(() => setLoading(false))
    } else {
      const mockUser = { id: 123456789, username: "test", first_name: "Test" as string }
      const mockProfile = { user_id: mockUser.id, username: mockUser.username, full_name: mockUser.first_name, registration_date: "", balance: 0 }
      setUser(mockUser)
      setLoading(true)
      Promise.all([
        api.getProfile(mockUser.id, mockUser.username, mockUser.first_name).then(setProfile).catch(() => setProfile(mockProfile)),
        api.getAdminIds().then((r) => setAdminIds(r.admin_ids)).catch(() => setAdminIds([])),
      ]).finally(() => setLoading(false))
    }
  }, [tgUser?.id])

  const loadPurchases = useCallback(() => {
    if (!user) return
    api.getPurchases(user.id).then(setPurchases).catch((e) => setError(e.message))
  }, [user])

  useEffect(() => {
    if ((screen === "purchases" || screen === "profile") && user) loadPurchases()
  }, [screen, user, loadPurchases])

  const switchLang = () => setLang((l) => (l === "ru" ? "en" : "ru"))

  if (!user) {
    return (
      <div className="app">
        <p>Загрузка… / Loading…</p>
      </div>
    )
  }

  return (
    <div className="app">
      {error && (
        <div className="error" role="alert">
          {error}
          <button type="button" onClick={() => setError(null)}>×</button>
        </div>
      )}
      {screen === "home" && (
        <HomeScreen
          lang={lang}
          profile={profile}
          isAdmin={isAdmin}
          onProfile={() => setScreen("profile")}
          onBuy={() => setScreen("buy")}
          onPurchases={() => setScreen("purchases")}
          onAdmin={() => setScreen("admin")}
          onLang={switchLang}
        />
      )}
      {screen === "profile" && (
        <ProfileScreen
          lang={lang}
          profile={profile}
          purchases={purchases}
          loading={loading}
          onBack={() => setScreen("home")}
          onLang={switchLang}
          onBuy={() => setScreen("buy")}
          onPurchases={() => setScreen("purchases")}
        />
      )}
      {screen === "purchases" && (
        <PurchasesScreen
          lang={lang}
          purchases={purchases}
          loading={loading}
          onBack={() => setScreen("home")}
          onLang={switchLang}
        />
      )}
      {screen === "buy" && (
        <BuyStarsScreen
          lang={lang}
          user={user}
          profile={profile}
          isAdmin={!!isAdmin}
          onBack={() => setScreen("home")}
          onLang={switchLang}
          onError={setError}
        />
      )}
      {screen === "admin" && isAdmin && (
        <AdminScreen lang={lang} user={user} onBack={() => setScreen("home")} onLang={switchLang} onError={setError} />
      )}
      {screen !== "admin" && (
        <BottomNav lang={lang} screen={screen} onNavigate={(s) => setScreen(s)} />
      )}
    </div>
  )
}

function BottomNav({
  lang,
  screen,
  onNavigate,
}: {
  lang: Lang
  screen: Screen
  onNavigate: (s: Screen) => void
}) {
  const tabs: { screen: Screen; labelKey: string; icon: string }[] = [
    { screen: "home", labelKey: "navHome", icon: "🏠" },
    { screen: "buy", labelKey: "navMarket", icon: "⭐" },
    { screen: "purchases", labelKey: "navPurchases", icon: "📋" },
    { screen: "profile", labelKey: "navProfile", icon: "👤" },
  ]
  const active = screen === "admin" ? "profile" : screen
  return (
    <nav className="bottom-nav" aria-label="Navigation">
      {tabs.map(({ screen: s, labelKey, icon }) => (
        <button
          key={s}
          type="button"
          className={`bottom-nav-item ${active === s ? "active" : ""}`}
          onClick={() => onNavigate(s)}
        >
          <span className="icon">{icon}</span>
          <span>{t(lang, labelKey)}</span>
        </button>
      ))}
    </nav>
  )
}

function HomeScreen({
  lang,
  profile,
  isAdmin,
  onProfile,
  onBuy,
  onPurchases,
  onAdmin,
  onLang,
}: {
  lang: Lang
  profile: Profile | null
  isAdmin: boolean
  onProfile: () => void
  onBuy: () => void
  onPurchases: () => void
  onAdmin: () => void
  onLang: () => void
}) {
  const displayName = profile?.full_name || "—"
  const username = profile?.username ? `@${profile.username}` : ""

  return (
    <div className="screen">
      <div className="profile-strip">
        <div className="profile-strip-avatar" aria-hidden />
        <div className="profile-strip-info">
          <p className="profile-strip-name">{displayName}</p>
          <p className="profile-strip-username">{username}</p>
        </div>
        <div className="profile-strip-actions">
          <button type="button" onClick={onLang} title={t(lang, "lang")} aria-label={t(lang, "lang")}>
            ⚙
          </button>
          {isAdmin && (
            <button type="button" className="admin-link" onClick={onAdmin} title={t(lang, "admin")}>
              {t(lang, "admin")}
            </button>
          )}
        </div>
      </div>
      <div className="screen-content">
        <div className="wallet-block">
          <p className="amount">{profile ? `${profile.balance.toFixed(0)}` : "0"} ₽</p>
          <p className="label">{t(lang, "inWallet")}</p>
        </div>
        <div className="cards-grid">
          <button type="button" className="block-card" onClick={onBuy}>
            <span className="block-card-title">{t(lang, "buyStarsShort")}</span>
            <span className="block-card-sub">{t(lang, "buyStarsSub")}</span>
            <span className="block-card-check" aria-hidden>✓</span>
          </button>
          <button type="button" className="block-card" onClick={onPurchases}>
            <span className="block-card-title">{t(lang, "myPurchases")}</span>
            <span className="block-card-sub">{t(lang, "myPurchasesSub")}</span>
            <span className="block-card-check" aria-hidden>✓</span>
          </button>
        </div>
      </div>
    </div>
  )
}

function ProfileScreen({
  lang,
  profile,
  purchases,
  loading,
  onBack,
  onLang,
  onBuy,
  onPurchases,
}: {
  lang: Lang
  profile: Profile | null
  purchases: Purchase[]
  loading: boolean
  onBack: () => void
  onLang: () => void
  onBuy: () => void
  onPurchases: () => void
}) {
  return (
    <div className="screen">
      <header className="screen-header">
        <button type="button" className="back" onClick={onBack}>← {t(lang, "back")}</button>
        <h2>{t(lang, "profile")}</h2>
        <button type="button" className="lang" onClick={onLang}>{lang === "ru" ? "EN" : "RU"}</button>
      </header>
      <div className="screen-content">
        <div className="profile-wallet-block">
          <p className="amount">{profile ? `${profile.balance.toFixed(0)}` : "0"} ₽</p>
          <p className="label">{t(lang, "inWallet")}</p>
        </div>
        <div className="profile-actions">
          <button type="button" className="action-card" onClick={onBuy}>
            <span>{t(lang, "forPurchases")}</span>
            <span className="arrow">→</span>
          </button>
          <button type="button" className="action-card secondary" onClick={onPurchases}>
            <span>{t(lang, "myPurchases")}</span>
            <span className="arrow">→</span>
          </button>
        </div>
        <section className="section">
          <h3 className="section-title">{t(lang, "transactionHistory")}</h3>
          {loading && <p className="hint">…</p>}
          {!loading && purchases.length === 0 && (
            <p className="history-placeholder">{t(lang, "transactionHistoryEmpty")}</p>
          )}
          {!loading && purchases.length > 0 && (
            <ul className="purchases">
              {purchases.map((p) => (
                <li key={p.id} className="purchase-card">
                  {p.amount} ⭐ {p.game_username ? `@${p.game_username}` : ""} — {p.total_price} ₽ ({p.purchase_date})
                </li>
              ))}
            </ul>
          )}
        </section>
      </div>
    </div>
  )
}

function PurchasesScreen({
  lang,
  purchases,
  loading,
  onBack,
  onLang,
}: {
  lang: Lang
  purchases: Purchase[]
  loading: boolean
  onBack: () => void
  onLang: () => void
}) {
  return (
    <div className="screen">
      <header className="screen-header">
        <button type="button" className="back" onClick={onBack}>← {t(lang, "back")}</button>
        <h2>{t(lang, "myPurchases")}</h2>
        <button type="button" className="lang" onClick={onLang}>{lang === "ru" ? "EN" : "RU"}</button>
      </header>
      <div className="screen-content">
        <section className="section">
          <h3 className="section-title">{t(lang, "transactionHistory")}</h3>
          {loading && <p className="hint">…</p>}
          {!loading && purchases.length === 0 && (
            <p className="history-placeholder">{t(lang, "transactionHistoryEmpty")}</p>
          )}
          {!loading && purchases.length > 0 && (
            <ul className="purchases">
              {purchases.map((p) => (
                <li key={p.id} className="purchase-card">
                  {p.amount} ⭐ {p.game_username ? `@${p.game_username}` : ""} — {p.total_price} ₽ ({p.purchase_date})
                </li>
              ))}
            </ul>
          )}
        </section>
      </div>
    </div>
  )
}

function BuyStarsScreen({
  lang,
  user,
  profile,
  isAdmin,
  onBack,
  onLang,
  onError,
}: {
  lang: Lang
  user: User
  profile: Profile | null
  isAdmin: boolean
  onBack: () => void
  onLang: () => void
  onError: (s: string) => void
}) {
  const [step, setStep] = useState<BuyStep>(1)
  const [amount, setAmount] = useState("100")
  const [recipient, setRecipient] = useState("")
  const [method, setMethod] = useState<"card" | "sbp">("card")
  const [price, setPrice] = useState<{ price_per_unit: number; total_price: number } | null>(null)
  const [orderId, setOrderId] = useState<string | null>(null)
  const [paymentUrl, setPaymentUrl] = useState("")
  const [loading, setLoading] = useState(false)
  const [completed, setCompleted] = useState(false)

  const handleStep1 = () => {
    const n = parseInt(amount, 10)
    if (isNaN(n) || n < 1 || n > 100000) {
      onError("Введите число от 1 до 100000")
      return
    }
    setLoading(true)
    api
      .getStarsPrice(n)
      .then((r) => {
        setPrice({ price_per_unit: r.price_per_unit, total_price: r.total_price })
        setStep(2)
      })
      .catch((e) => onError(e.message))
      .finally(() => setLoading(false))
  }

  const handleStep2 = () => {
    const u = recipient.replace(/^@/, "").trim()
    if (!u) {
      onError("Введите username получателя")
      return
    }
    setRecipient(u)
    setStep(3)
  }

  const handleStep3 = () => {
    setStep(4)
  }

  const handlePay = () => {
    const n = parseInt(amount, 10)
    if (!price || isNaN(n)) return
    setLoading(true)
    const returnUrl = window.location.href
    api
      .createStarsOrder({
        user_id: user.id,
        username: user.username,
        full_name: [user.first_name, user.last_name].filter(Boolean).join(" "),
        stars_amount: n,
        recipient_username: recipient.startsWith("@") ? recipient : `@${recipient}`,
        payment_method: method,
        return_url: returnUrl,
      })
      .then((r) => {
        setOrderId(r.order_id)
        setPaymentUrl(r.payment_url || "")
      })
      .catch((e) => onError(e.message))
      .finally(() => setLoading(false))
  }

  const handleCompleteTest = () => {
    if (!orderId || !isAdmin) return
    setLoading(true)
    api
      .postAdminCompleteOrder(orderId, user.id)
      .then(() => setCompleted(true))
      .catch((e) => onError(e.message))
      .finally(() => setLoading(false))
  }

  return (
    <div className="screen">
      <header className="screen-header">
        <button type="button" className="back" onClick={onBack}>← {t(lang, "back")}</button>
        <h2>{t(lang, "buyStars")}</h2>
        <button type="button" className="lang" onClick={onLang}>{lang === "ru" ? "EN" : "RU"}</button>
      </header>
      <div className="screen-content">
      {step === 1 && (
        <section className="section">
          <div className="form-block form">
            <label>{t(lang, "amount")}</label>
            <input
              type="number"
              min={1}
              max={100000}
              value={amount}
              onChange={(e) => setAmount(e.target.value)}
            />
            <button type="button" onClick={handleStep1} disabled={loading}>{t(lang, "next")}</button>
          </div>
        </section>
      )}

      {step === 2 && price && (
        <section className="section">
          <div className="form-block form">
            <p>{t(lang, "amount")}: {amount} ⭐</p>
            <p>{t(lang, "pricePerUnit")}: {price.price_per_unit} ₽</p>
            <p><strong>{t(lang, "totalPrice")}: {price.total_price} ₽</strong></p>
            <label>{t(lang, "recipientUsername")}</label>
            <input
              type="text"
              placeholder="@username"
              value={recipient}
              onChange={(e) => setRecipient(e.target.value)}
            />
            <button type="button" onClick={handleStep2}>{t(lang, "next")}</button>
          </div>
        </section>
      )}

      {step === 3 && (
        <section className="section">
          <div className="form-block form">
            <p>{t(lang, "totalPrice")}: {price?.total_price} ₽</p>
            <p>{t(lang, "recipientUsername")}: @{recipient}</p>
            <label>{t(lang, "pay")}</label>
            <div className="methods">
              <button type="button" className={method === "card" ? "active" : ""} onClick={() => setMethod("card")}>{t(lang, "card")}</button>
              <button type="button" className={method === "sbp" ? "active" : ""} onClick={() => setMethod("sbp")}>{t(lang, "sbp")}</button>
            </div>
            <button type="button" onClick={handleStep3}>{t(lang, "next")}</button>
          </div>
        </section>
      )}

      {step === 4 && (
        <section className="section">
          <div className="form-block form">
            <p>{t(lang, "totalPrice")}: {price?.total_price} ₽ | {method}</p>
            {!orderId && (
              <button type="button" onClick={handlePay} disabled={loading}>{t(lang, "createOrder")}</button>
            )}
            {orderId && (
              <div className="order-result">
                <p><strong>{t(lang, "orderCreated")}</strong></p>
                <p>{t(lang, "orderId")}: <code>{orderId}</code></p>
                {!paymentUrl && <p className="test-mode">{t(lang, "testMode")}</p>}
                {paymentUrl && (
                  <a href={paymentUrl} target="_blank" rel="noopener noreferrer">{t(lang, "goToPayment")}</a>
                )}
                {isAdmin && !paymentUrl && !completed && (
                  <button type="button" onClick={handleCompleteTest} disabled={loading}>{t(lang, "completeOrderTest")}</button>
                )}
                {completed && <p className="test-mode">✓ Заказ завершён, звёзды отправлены (тест)</p>}
              </div>
            )}
          </div>
        </section>
      )}
      </div>
    </div>
  )
}

function AdminScreen({
  lang,
  user,
  onBack,
  onLang,
  onError,
}: {
  lang: Lang
  user: User
  onBack: () => void
  onLang: () => void
  onError: (s: string) => void
}) {
  const [prices, setPrices] = useState<StarPriceTier[]>([])
  const [loading, setLoading] = useState(false)
  const [saved, setSaved] = useState(false)

  useEffect(() => {
    api.getStarsPrices().then((r) => setPrices(r.prices)).catch((e) => onError(e.message))
  }, [onError])

  const handleSave = () => {
    if (!prices.length) return
    setLoading(true)
    api
      .putAdminStarPrices(user.id, prices)
      .then((r) => {
        setPrices(r.prices)
        setSaved(true)
        setTimeout(() => setSaved(false), 2000)
      })
      .catch((e) => onError(e.message))
      .finally(() => setLoading(false))
  }

  const updatePrice = (index: number, field: "amount" | "price", value: number) => {
    setPrices((prev) => {
      const next = [...prev]
      next[index] = { ...next[index], [field]: value }
      return next
    })
  }

  return (
    <div className="screen">
      <header className="screen-header">
        <button type="button" className="back" onClick={onBack}>← {t(lang, "back")}</button>
        <h2>{t(lang, "admin")}</h2>
        <button type="button" className="lang" onClick={onLang}>{lang === "ru" ? "EN" : "RU"}</button>
      </header>
      <div className="screen-content">
      <section className="section">
        <h3 className="section-title">{t(lang, "adminPrices")}</h3>
        <div className="form-block">
      <table className="prices-table">
        <thead>
          <tr>
            <th>{t(lang, "fromAmount")}</th>
            <th>Price (₽)</th>
          </tr>
        </thead>
        <tbody>
          {prices.map((row, i) => (
            <tr key={i}>
              <td>
                <input
                  type="number"
                  value={row.amount}
                  onChange={(e) => updatePrice(i, "amount", parseInt(e.target.value, 10) || 0)}
                />
              </td>
              <td>
                <input
                  type="number"
                  step={0.01}
                  value={row.price}
                  onChange={(e) => updatePrice(i, "price", parseFloat(e.target.value) || 0)}
                />
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      <button type="button" className="menu-item primary" onClick={handleSave} disabled={loading}>
        {saved ? t(lang, "saved") : t(lang, "save")}
      </button>
        </div>
      </section>
      </div>
    </div>
  )
}

export default App
