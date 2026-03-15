const currencyFormatter = new Intl.NumberFormat("ru-RU", {
  style: "currency",
  currency: "KZT",
  maximumFractionDigits: 0,
});

export function useCurrency() {
  function formatPrice(value) {
    return currencyFormatter.format(Number(value) || 0);
  }

  return {
    formatPrice,
  };
}
