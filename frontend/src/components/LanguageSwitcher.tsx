import { useTranslation } from "react-i18next";
import { LANGUAGES, setLanguage, type LanguageCode } from "../i18n";

export default function LanguageSwitcher() {
  const { i18n } = useTranslation();
  const current = i18n.language as LanguageCode;

  return (
    <div className="flex rounded-lg border border-demo-border overflow-hidden">
      {LANGUAGES.map(({ code, label }) => (
        <button
          key={code}
          type="button"
          onClick={() => setLanguage(code)}
          className={[
            "px-2.5 py-1.5 text-xs font-medium transition-colors",
            current === code
              ? "bg-demo-accent text-white"
              : "bg-demo-surface text-demo-text-muted hover:text-demo-text hover:bg-demo-muted/30",
          ].join(" ")}
          title={code === "en" ? "English" : "Русский"}
        >
          {label}
        </button>
      ))}
    </div>
  );
}
