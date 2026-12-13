import { useEffect, useState } from 'react';
import { startRecording } from './recording';

const PRODUCTS = [
  { id: 'fern', name: 'Boston fern', price: 14 },
  { id: 'fig', name: 'Fiddle-leaf fig', price: 32 },
  { id: 'monstera', name: 'Monstera', price: 27 },
  { id: 'cactus', name: 'Barrel cactus', price: 9 },
  { id: 'pothos', name: 'Golden pothos', price: 11 },
  { id: 'palm', name: 'Parlour palm', price: 19 },
];

type Step = 'browse' | 'details' | 'done';

/** A fictional shop. Every click target is plain HTML so rrweb records it as-is. */
export function Shop({ onFinish }: { onFinish: () => void }) {
  const [cart, setCart] = useState<string[]>([]);
  const [step, setStep] = useState<Step>('browse');

  useEffect(() => {
    startRecording();
  }, []);

  const total = cart.reduce((s, id) => s + (PRODUCTS.find((p) => p.id === id)?.price ?? 0), 0);

  return (
    <div className="shop">
      <header className="shop-header">
        <strong>Fern &amp; Fig</strong> <span className="muted">(fictional demo shop)</span>
        <span className="cart" data-testid="cart">
          Cart: {cart.length} item{cart.length === 1 ? '' : 's'}, £{total}
        </span>
      </header>

      {step === 'browse' && (
        <>
          <div className="grid">
            {PRODUCTS.map((p) => (
              <div className="card" key={p.id}>
                <div className="pic" aria-hidden />
                <div>{p.name}</div>
                <div className="muted">£{p.price}</div>
                <button data-testid={`add-${p.id}`} onClick={() => setCart((c) => [...c, p.id])}>
                  Add to cart
                </button>
              </div>
            ))}
          </div>
          <div className="row">
            {/* Deliberately does nothing: a dead-click and rage-click target. */}
            <button className="secondary" data-testid="coupon">
              Apply coupon
            </button>
            <button data-testid="checkout" disabled={cart.length === 0} onClick={() => setStep('details')}>
              Checkout
            </button>
          </div>
        </>
      )}

      {step === 'details' && (
        <form
          className="details"
          onSubmit={(e) => {
            e.preventDefault();
            setStep('done');
          }}
        >
          <label>
            Name <input data-testid="name" autoComplete="off" />
          </label>
          <label>
            Postcode <input data-testid="postcode" autoComplete="off" />
          </label>
          <button data-testid="pay" type="submit">
            Pay £{total}
          </button>
        </form>
      )}

      {step === 'done' && (
        <div className="done">
          <p>Order placed. Thank you.</p>
          <button data-testid="finish" onClick={onFinish}>
            Stop recording and compare
          </button>
        </div>
      )}
    </div>
  );
}
