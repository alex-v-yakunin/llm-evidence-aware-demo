import { useEffect, useRef, useState } from "react";
import { Trans, useTranslation } from "react-i18next";
import { useThemeStore } from "../state/themeStore";

// ── HLD Mermaid source ────────────────────────────────────────────────────────
// High-level architecture of the FICTIONAL StreamCore platform described in the corpus.
// Based on SYS-001..SYS-009 YAML files and ADR-001, ADR-007, ADR-011.

const HLD_MERMAID = `flowchart TD
    MobileClient["Mobile Client"]
    WebClient["Web Browser"]

    subgraph authDomain ["Auth Domain  ·  ADR-001"]
        MobileGW["SYS-003\\nMobile API Gateway\\n(JWT validation)"]
        WebGW["SYS-004\\nWeb API Gateway\\n(JWT validation)"]
        AuthService["SYS-001\\nAuthService\\n(issues RS256 JWT)"]
    end

    subgraph usersDomain ["Users Domain"]
        UserService["SYS-002\\nUserService\\n(accounts + profiles)"]
    end

    subgraph paymentsDomain ["Payments Domain  ·  ADR-007"]
        PaymentService["SYS-005\\nPaymentService\\n(async queue)"]
        LedgerService["SYS-006\\nLedgerService\\n(idempotency · 7-day TTL)"]
    end

    subgraph streamingDomain ["Streaming Domain  ·  ADR-011"]
        StreamingOrch["SYS-009\\nStreamingOrchestrator\\n(session mgmt)"]
        CDNService["SYS-007\\nCDNService\\n(edge autoscaling)"]
    end

    NotifService["SYS-008\\nNotificationService\\n(email + push)"]

    MobileClient -->|"JWT bearer"| MobileGW
    WebClient -->|"JWT bearer"| WebGW
    MobileGW -->|"verify public key"| AuthService
    WebGW -->|"verify public key"| AuthService
    UserService --> AuthService

    MobileGW --> PaymentService
    MobileGW --> StreamingOrch
    WebGW --> PaymentService
    WebGW --> StreamingOrch

    PaymentService -->|"idempotency check"| LedgerService
    LedgerService -->|"commit ok"| PaymentService
    PaymentService -->|"payment events"| NotifService
    UserService -->|"account events"| NotifService

    StreamingOrch -->|"paying concurrency\\n(every 30s)"| CDNService`;

// ── StreamCore description block keys ────────────────────────────────────────

const DESCRIPTION_BLOCKS = [
  { titleKey: "corpus.systemAuthTitle",     badgeKey: "corpus.systemAuthBadge",     bodyKey: "corpus.systemAuthBody" },
  { titleKey: "corpus.systemUsersTitle",    badgeKey: "corpus.systemUsersBadge",    bodyKey: "corpus.systemUsersBody" },
  { titleKey: "corpus.systemPaymentsTitle", badgeKey: "corpus.systemPaymentsBadge", bodyKey: "corpus.systemPaymentsBody" },
  { titleKey: "corpus.systemStreamingTitle",badgeKey: "corpus.systemStreamingBadge",bodyKey: "corpus.systemStreamingBody" },
] as const;

// ── Mermaid diagram ───────────────────────────────────────────────────────────

function MermaidDiagram({ source }: { source: string }) {
  const ref = useRef<HTMLDivElement>(null);
  const { isDark } = useThemeStore();
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!ref.current) return;
    let cancelled = false;

    import("mermaid").then((mod) => {
      if (cancelled) return;
      const mermaid = mod.default;
      mermaid.initialize({
        startOnLoad: false,
        theme: isDark ? "dark" : "default",
        fontFamily: "JetBrains Mono, Fira Code, monospace",
        flowchart: { curve: "basis" },
      });

      if (!ref.current) return;
      ref.current.removeAttribute("data-processed");
      ref.current.textContent = source;
      mermaid.run({ nodes: [ref.current] }).catch((e) => {
        if (!cancelled) setError(String(e));
      });
    });

    return () => {
      cancelled = true;
    };
  }, [source, isDark]);

  if (error) {
    return (
      <pre className="text-xs text-demo-accent-amber bg-demo-surface p-3 rounded border border-demo-border overflow-auto">
        {error}
      </pre>
    );
  }

  return (
    <div
      ref={ref}
      className="mermaid overflow-auto text-center"
      style={{ minHeight: "200px" }}
    />
  );
}

// ── Main panel ────────────────────────────────────────────────────────────────

interface Props {
  onSwitchToDocuments: () => void;
}

export default function CorpusSystemPanel({ onSwitchToDocuments }: Props) {
  const { t } = useTranslation();

  return (
    <div className="flex flex-col gap-6 overflow-y-auto h-full pr-1">

      {/* ── Block 1: StreamCore description ── */}
      <section>
        <h3 className="text-demo-base font-semibold text-demo-accent mb-1">
          {t("corpus.systemPlatformTitle")}
        </h3>
        <p className="text-demo-sm text-demo-text-muted mb-4">
          <Trans
            i18nKey="corpus.systemPlatformIntro"
            components={[
              <button
                key="docs-link"
                onClick={onSwitchToDocuments}
                className="text-demo-accent hover:underline"
              />,
            ]}
          />
        </p>

        <div className="flex flex-col gap-3">
          {DESCRIPTION_BLOCKS.map(({ titleKey, badgeKey, bodyKey }) => (
            <div
              key={titleKey}
              className="bg-demo-surface border border-demo-border rounded-lg p-3"
            >
              <div className="flex items-center gap-2 mb-1.5">
                <span className="text-demo-sm font-semibold text-demo-text">{t(titleKey)}</span>
                <span className="text-xs font-mono text-demo-text-muted bg-demo-bg border border-demo-border rounded px-1.5 py-0.5">
                  {t(badgeKey)}
                </span>
              </div>
              <p className="text-demo-sm text-demo-text-muted leading-relaxed">{t(bodyKey)}</p>
            </div>
          ))}
        </div>
      </section>

      {/* ── Block 2: HLD ── */}
      <section>
        <h3 className="text-demo-base font-semibold text-demo-accent mb-1">
          {t("corpus.systemHldTitle")}
        </h3>
        <p className="text-demo-sm text-demo-text-muted mb-3">
          {t("corpus.systemHldIntro")}
        </p>
        <div className="bg-demo-surface border border-demo-border rounded-lg p-4 overflow-auto">
          <MermaidDiagram source={HLD_MERMAID} />
        </div>
      </section>
    </div>
  );
}
