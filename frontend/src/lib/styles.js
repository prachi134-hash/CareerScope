const variants = {
  dark: "border-ink bg-ink text-white",
  accent: "border-accent bg-accent text-white",
  outline: "border-ink bg-white text-ink",
};

export const buttonClass = (variant = "dark") =>
  `inline-block border px-[18px] py-2.5 text-center font-mono text-xs font-medium disabled:cursor-not-allowed disabled:opacity-50 ${variants[variant]}`;
