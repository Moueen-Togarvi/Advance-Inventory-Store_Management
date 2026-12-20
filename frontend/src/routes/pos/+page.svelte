<script lang="ts">
  import { onMount } from 'svelte';
  import { Check, CircleUserRound, Clock3, CreditCard, Grid2X2, Home, Minus, Package, Plus, Search, Settings, ShoppingBag, ShoppingCart, Trash2, Wallet, X } from 'lucide-svelte';

  type Product = { id: string; name: string; sku: string | null; price: number; stock: number; category: string };
  type CartItem = Product & { quantity: number };
  let products = $state<Product[]>([]);
  let cart = $state<CartItem[]>([]);
  let categories = $derived(['All', ...new Set(products.map((p) => p.category))]);
  let category = $state('All');
  let query = $state('');
  let payment = $state('CASH');
  let fulfillment = $state('DINE_IN');
  let paid = $state(0);
  let notice = $state('');
  let busy = $state(false);
  let cashierId = $state('');
  let filtered = $derived(products.filter((p) => (category === 'All' || p.category === category) && `${p.name} ${p.sku}`.toLowerCase().includes(query.toLowerCase())));
  let subtotal = $derived(cart.reduce((sum, p) => sum + p.price * p.quantity, 0));
  let due = $derived(Math.max(0, subtotal - paid));

  onMount(async () => {
    const [userRes, productRes] = await Promise.all([fetch('/api/auth/me'), fetch('/api/products')]);
    if (userRes.ok) cashierId = (await userRes.json()).user.id;
    if (productRes.ok) products = (await productRes.json()).map((p: { id: string; name: string; sku: string | null; sellingPrice: number; quantity: number; category?: { name: string } | null }) => ({ id: p.id, name: p.name, sku: p.sku, price: Number(p.sellingPrice), stock: p.quantity, category: p.category?.name ?? 'Other' }));
  });
  function add(p: Product) { const found = cart.find((x) => x.id === p.id); if (found) { if (found.quantity < p.stock) found.quantity++; cart = [...cart]; } else if (p.stock > 0) cart = [...cart, { ...p, quantity: 1 }]; }
  function adjust(id: string, delta: number) { cart = cart.map((p) => p.id === id ? { ...p, quantity: Math.max(1, Math.min(p.stock, p.quantity + delta)) } : p); }
  async function checkout() {
    if (!cart.length || !cashierId) return;
    busy = true; notice = '';
    try {
      const res = await fetch('/api/sales', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ cashierId, fulfillmentType: fulfillment, items: cart.map((p) => ({ productId: p.id, quantity: p.quantity, unitPrice: p.price })), payments: [{ amount: paid || subtotal, method: payment }] }) });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error);
      notice = `Sale ${data.invoiceNumber} completed`;
      cart = []; paid = 0;
      const refresh = await fetch('/api/products');
      if (refresh.ok) products = (await refresh.json()).map((p: { id: string; name: string; sku: string | null; sellingPrice: number; quantity: number; category?: { name: string } | null }) => ({ id: p.id, name: p.name, sku: p.sku, price: Number(p.sellingPrice), stock: p.quantity, category: p.category?.name ?? 'Other' }));
    } catch (err) { notice = err instanceof Error ? err.message : 'Sale failed'; }
    busy = false;
  }
</script>

<svelte:head><title>POS | StockPilot</title></svelte:head>
<main class="pos-screen">
  <aside class="pos-rail"><a href="/" class="rail-brand" aria-label="Dashboard"><ShoppingBag size={22} /></a><nav><a href="/" aria-label="Home"><Home size={18}/></a><a class="selected" href="/pos" aria-label="POS"><Grid2X2 size={18}/></a><a href="/products" aria-label="Products"><Package size={18}/></a><a href="/reports" aria-label="Reports"><Clock3 size={18}/></a><a href="/customers" aria-label="Customers"><CircleUserRound size={18}/></a></nav><a class="rail-settings" href="/" aria-label="Settings"><Settings size={18}/></a></aside>
  <section class="pos-catalog"><header class="catalog-head"><div><p class="date">Inventory · Point of sale</p><h1>StockPilot <span>Store</span></h1></div><label class="pos-search"><Search size={16}/><input bind:value={query} placeholder="Search products or scan SKU"/><span>⌕</span></label></header><div class="catalog-title"><h2>Find products</h2><span>{filtered.length} items</span></div><div class="category-strip">{#each categories as c}<button class:active={category === c} onclick={() => (category = c)}>{c}</button>{/each}</div><div class="product-grid">{#each filtered as product}<button class="product-card" disabled={!product.stock} aria-label={`Add ${product.name} to order`} onclick={() => add(product)}><div class="product-visual"><Package size={28}/></div><div class="product-info"><strong>{product.name}</strong><span class="price">Rs. {product.price.toLocaleString()}</span></div><p class="product-meta">{#if product.sku}{product.sku} · {/if}{product.stock} in stock</p></button>{:else}<div class="empty-products">No products found</div>{/each}</div></section>
  <aside class="order-panel"><header class="order-head"><div><h2>My Order</h2><p>{cart.length} items in your cart</p></div><button aria-label="Clear order" class="clear-order" onclick={() => (cart = [])}><X size={16}/></button></header><div class="fulfillment"><button class:chosen={fulfillment === 'DINE_IN'} aria-pressed={fulfillment === 'DINE_IN'} onclick={() => (fulfillment = 'DINE_IN')}>Dine in</button><button class:chosen={fulfillment === 'PICK_UP'} aria-pressed={fulfillment === 'PICK_UP'} onclick={() => (fulfillment = 'PICK_UP')}>Pick up</button><button class:chosen={fulfillment === 'DELIVERY'} aria-pressed={fulfillment === 'DELIVERY'} onclick={() => (fulfillment = 'DELIVERY')}>Delivery</button></div><div class="cart-list">{#each cart as item}<article class="cart-item"><div class="cart-thumb"><Package size={18}/></div><div class="cart-details"><strong>{item.name}</strong><small>{item.sku}</small><b>Rs. {(item.price * item.quantity).toLocaleString()}</b></div><div class="cart-controls"><button aria-label="Remove item" onclick={() => (cart = cart.filter((x) => x.id !== item.id))}><Trash2 size={13}/></button><div><button aria-label="Decrease" onclick={() => adjust(item.id, -1)}><Minus size={12}/></button><span>{item.quantity}</span><button aria-label="Increase" onclick={() => adjust(item.id, 1)}><Plus size={12}/></button></div></div></article>{:else}<div class="empty-cart"><ShoppingCart size={30}/><strong>Your order is empty</strong><span>Add products to get started</span></div>{/each}</div><div class="order-bottom"><div class="totals"><div><span>Items</span><b>Rs. {subtotal.toLocaleString()}</b></div><div><span>Discount</span><b class="discount">Rs. 0</b></div><div class="grand-total"><strong>Total amount</strong><strong>Rs. {subtotal.toLocaleString()}</strong></div></div><section class="payments"><h3>Payments</h3><div class="pay-methods"><button class:chosen={payment === 'CASH'} onclick={() => (payment = 'CASH')}><Wallet size={14}/>Cash</button><button class:chosen={payment === 'BANK_CARD'} onclick={() => (payment = 'BANK_CARD')}><CreditCard size={14}/>Card</button><button class:chosen={payment === 'JAZZCASH'} onclick={() => (payment = 'JAZZCASH')}>JazzCash</button><button class:chosen={payment === 'EASYPAISA'} onclick={() => (payment = 'EASYPAISA')}>Easypaisa</button><button class:chosen={payment === 'UDHAR'} onclick={() => (payment = 'UDHAR')}>Udhaar</button></div><label class="paid-field">Paid amount<input type="number" min="0" bind:value={paid} placeholder={`Rs. ${subtotal.toLocaleString()}`}/></label><p class="due-row"><span>Remaining</span><b>Rs. {due.toLocaleString()}</b></p></section>{#if notice}<p class="sale-notice" role="status">{notice}</p>{/if}<button class="checkout" disabled={!cart.length || busy} onclick={checkout}>{busy ? 'Processing…' : 'Checkout'}<Check size={16}/></button></div></aside>
</main>
