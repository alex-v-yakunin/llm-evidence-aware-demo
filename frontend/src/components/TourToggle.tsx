import { useTranslation } from "react-i18next";
import { useTourStore } from "../state/tourStore";

export default function TourToggle() {
  const { t } = useTranslation();
  const { isGuidedMode, setGuidedMode } = useTourStore();

  function handleToggle() {
    setGuidedMode(!isGuidedMode);
  }

  return (
    <button
      onClick={handleToggle}
      data-tour="tour-toggle"
      title={isGuidedMode ? t("tour.toggleOffTitle") : t("tour.toggleOnTitle")}
      className={[
        "flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg border text-demo-sm",
        "font-medium transition-colors duration-150",
        isGuidedMode
          ? "border-demo-accent bg-demo-accent/10 text-demo-accent"
          : "border-demo-border bg-demo-surface text-demo-text-muted hover:border-demo-muted hover:text-demo-text",
      ].join(" ")}
    >
      <span className="text-base leading-none">{isGuidedMode ? "◉" : "◎"}</span>
      <span className="hidden sm:inline">
        {isGuidedMode ? t("tour.toggleLabelOn") : t("tour.toggleLabelOff")}
      </span>
    </button>
  );
}
