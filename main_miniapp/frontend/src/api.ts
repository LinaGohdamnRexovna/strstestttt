const API_BASE = (import.meta as { env?: { VITE_API_URL?: string } }).env?.VITE_API_URL ?? "http://localhost:8000"

async function request<T>(
  path: string,
  options?: RequestInit & { params?: Record<string, string | number> }
): Promise<T> {
  const { params, ...init } = options ?? {}
  const url = new URL(path, API_BASE)
  if (params) {
    Object.entries(params).forEach(([k, v]) => url.searchParams.set(k, String(v)))
  }
  const res = await fetch(url.toString(), {
    ...init,
    headers: { "Content-Type": "application/json", ...init.headers },
  })
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }))
    throw new Error(typeof err.detail === "string" ? err.detail : JSON.stringify(err.detail))
  }
  return res.json() as Promise<T>
}

export interface Profile {
  user_id: number
  username: string | null
  full_name: string | null
  registration_date: string
  balance: number
}

export interface Purchase {
  id: number
  user_id: number
  amount: number
  price: number
  total_price: number
  purchase_date: string
  game_username: string | null
}

export interface StarsPrice {
  amount: number
  price_per_unit: number
  total_price: number
}

export interface StarPriceTier {
  amount: number
  price: number
}

export interface CreateOrderResponse {
  order_id: string
  payment_url: string
  total_price: number
}

export interface OrderStatusResponse {
  order_id: string
  status: string
}

export const api = {
  getProfile: (user_id: number, username?: string | null, full_name?: string | null) =>
    request<Profile>("/profile", {
      params: { user_id, ...(username != null && { username }), ...(full_name != null && { full_name }) },
    }),

  getPurchases: (user_id: number, limit = 20) =>
    request<Purchase[]>("/purchases", { params: { user_id, limit } }),

  getStarsPrice: (amount: number) =>
    request<StarsPrice>("/stars/price", { params: { amount } }),

  getStarsPrices: () =>
    request<{ prices: StarPriceTier[] }>("/stars/prices"),

  createStarsOrder: (body: {
    user_id: number
    username?: string | null
    full_name?: string | null
    stars_amount: number
    recipient_username: string
    payment_method: "card" | "sbp"
    return_url: string
  }) =>
    request<CreateOrderResponse>("/stars/order", { method: "POST", body: JSON.stringify(body) }),

  getOrderStatus: (order_id: string) =>
    request<OrderStatusResponse>(`/stars/order/${order_id}/status`),

  getAdminIds: () =>
    request<{ admin_ids: number[] }>("/admin/ids"),

  putAdminStarPrices: (user_id: number, prices: StarPriceTier[]) =>
    request<{ prices: StarPriceTier[] }>("/admin/stars/prices", {
      method: "PUT",
      body: JSON.stringify({ prices }),
      params: { user_id },
    }),

  postAdminCompleteOrder: (order_id: string, user_id: number) =>
    request<{ order_id: string; status: string }>(`/admin/orders/${order_id}/complete`, {
      method: "POST",
      params: { user_id },
    }),
}
