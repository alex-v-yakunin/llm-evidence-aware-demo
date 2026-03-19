import { useTranslation } from "react-i18next";

interface PlaceholderPanelProps {
  title: string;
  purpose: string;
  willShow: string[];
  accentColor?: string;
}

export default function PlaceholderPanel({
  title,
  purpose,
  willShow,
  accentColor = "text-demo-accent",
}: PlaceholderPanelProps) {
  const { t } = useTranslation();
  return (
    <div className="panel h-full min-h-[400px] flex flex-col gap-4">
      <div className="flex items-start justify-between">
        <div>
          <h2 className={`text-demo-2xl font-bold ${accentColor}`}>{title}</h2>
          <p className="text-demo-sm text-demo-text-muted mt-1">{purpose}</p>
        </div>
      </div>

      <div className="border border-demo-border rounded-lg p-4 bg-demo-bg/50">
        <p className="text-demo-sm font-medium text-demo-text-muted mb-3 uppercase tracking-wider">
          {t("placeholder.thisPanelWillShow")}
        </p>
        <ul className="space-y-2">
          {willShow.map((item, i) => (
            <li key={i} className="flex items-start gap-2 text-demo-sm text-demo-text">
              <span className="text-demo-muted mt-0.5">—</span>
              <span>{item}</span>
            </li>
          ))}
        </ul>
      </div>

      <div className="flex-1 flex items-center justify-center">
        <div className="text-center text-demo-text-muted">
          <div className="text-5xl opacity-20">⬡</div>
        </div>
      </div>
    </div>
  );
}
