import { Joyride, EVENTS, STATUS, type Controls, type EventData } from "react-joyride";
import { useTranslation } from "react-i18next";
import { useTourStore } from "../state/tourStore";

export default function GuidedTour() {
  const { t } = useTranslation();
  const { isTourRunning, stepIndex, setStep, endTour } = useTourStore();

  const steps = [
    {
      target: "body",
      placement: "center" as const,
      title: t("tour.step0Title"),
      content: t("tour.step0Content"),
    },
    {
      target: '[data-tour="tour-toggle"]',
      placement: "bottom" as const,
      title: t("tour.step1Title"),
      content: t("tour.step1Content"),
    },
    {
      target: '[data-tour="query-bar"]',
      placement: "bottom" as const,
      title: t("tour.step2Title"),
      content: t("tour.step2Content"),
    },
    {
      target: '[data-tour="presets-btn"]',
      placement: "bottom" as const,
      title: t("tour.step3Title"),
      content: t("tour.step3Content"),
    },
    {
      target: '[data-tour="run-btn"]',
      placement: "bottom" as const,
      title: t("tour.step4Title"),
      content: t("tour.step4Content"),
    },
    {
      target: '[data-tour="nav-tabs"]',
      placement: "bottom" as const,
      title: t("tour.step5Title"),
      content: t("tour.step5Content"),
    },
  ];

  function handleEvent(data: EventData, _controls: Controls) {
    const { status, type, index } = data;

    if (status === STATUS.FINISHED || status === STATUS.SKIPPED) {
      endTour();
      return;
    }

    if (type === EVENTS.STEP_AFTER || type === EVENTS.TARGET_NOT_FOUND) {
      setStep(index + 1);
    }
  }

  return (
    <Joyride
      steps={steps}
      run={isTourRunning}
      stepIndex={stepIndex}
      continuous
      onEvent={handleEvent}
      options={{
        primaryColor: "#6366f1",
        zIndex: 10000,
        showProgress: true,
        skipBeacon: true,
        buttons: ["back", "close", "primary", "skip"],
      }}
      locale={{
        back: t("tour.back"),
        close: t("tour.close"),
        last: t("tour.finish"),
        next: t("tour.next"),
        skip: t("tour.skip"),
      }}
    />
  );
}
