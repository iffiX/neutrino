import { useState } from "react";

import { DialogFrame } from "./dialog_frame";
import { Icon } from "./icon";
import { apiPost, describeError } from "../api_client";
import { t, useLanguage } from "../i18n";
import {
  KIND_TECHNOLOGIES,
  kindIcon,
  kindSummary,
  kindTechnology,
  kindTitle,
  technologyWord,
} from "../overlay_kinds";
import type {
  OverlayChoiceView,
  OverlayKindAddRequest,
  OverlayKindView,
} from "../api_types";

import "./module_catalog_modal.css";

/**
 * **+ Add access**: the catalog of the ways in, in the module catalog's
 * frame. A search box beside the title and a row of filters by technology
 * narrow a grid of cards, a filter showing while the hub runs a way in
 * under it; each card is a way in's icon, its name, one line
 * on it, its technology and a check at its top right. Checking a card adds
 * it to the end of the page's list, switched off, and unchecking takes it
 * off, at once. A way in that runs as applied stays checked and locked.
 */

/** The filter that shows every card. */
const ALL_TECHNOLOGIES = "all";

interface AccessCatalogModalProps {
  choice: OverlayChoiceView;
  /** Called with the hub's answer after a card was checked or unchecked. */
  onChanged: (view: OverlayChoiceView) => void;
  onClose: () => void;
}

export function AccessCatalogModal({
  choice,
  onChanged,
  onClose,
}: AccessCatalogModalProps) {
  // Redrawn when the panel's language changes.
  useLanguage();
  const [technology, setTechnology] = useState(ALL_TECHNOLOGIES);
  const [search, setSearch] = useState("");
  const [busyKey, setBusyKey] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const toggle = async (kind: OverlayKindView) => {
    const isAdded = choice.added.includes(kind.key);
    setBusyKey(kind.key);
    setError(null);
    const request: OverlayKindAddRequest = { key: kind.key };
    try {
      onChanged(
        await apiPost<OverlayChoiceView>(
          `/hub/overlay/kind/${isAdded ? "remove" : "add"}`,
          request,
        ),
      );
    } catch (cause: unknown) {
      setError(describeError(cause));
    } finally {
      setBusyKey(null);
    }
  };

  const entries = catalogOrder(choice.kinds);
  // A filter shows while this hub runs a way in under it.
  const technologies = KIND_TECHNOLOGIES.filter((each) =>
    entries.some((kind) => kindTechnology(kind.key) === each.id),
  ).map((each) => each.id);
  const searched = entries.filter((kind) => matchesSearch(kind, search));
  const shown = searched.filter(
    (kind) =>
      technology === ALL_TECHNOLOGIES ||
      kindTechnology(kind.key) === technology,
  );

  return (
    <DialogFrame
      title={t("ui.overlay.add_access")}
      icon="plus"
      className="dialog--wide"
      hasHeadClose={false}
      headAction={
        <input
          className="input module_catalog_search"
          placeholder={t("ui.module_catalog.search")}
          aria-label={t("ui.module_catalog.search")}
          value={search}
          onChange={(event) => {
            setSearch(event.target.value);
          }}
        />
      }
      foot={
        <button type="button" className="button" onClick={onClose}>
          {t("ui.module_catalog.close")}
        </button>
      }
      onClose={onClose}
    >
      <div className="module_catalog_filters">
        {[ALL_TECHNOLOGIES, ...technologies].map((id) => (
          <button
            key={id}
            type="button"
            className={`module_catalog_filter ${technology === id ? "module_catalog_filter--on" : ""}`}
            onClick={() => {
              setTechnology(id);
            }}
          >
            {id === ALL_TECHNOLOGIES
              ? t("ui.module_catalog.category_all")
              : technologyWord(id)}
            {id !== ALL_TECHNOLOGIES &&
              ` · ${searched.filter((kind) => kindTechnology(kind.key) === id).length}`}
          </button>
        ))}
      </div>
      {error !== null && (
        <div className="notice notice--error">
          <Icon name="alert" size={15} />
          <div className="notice_body">{error}</div>
        </div>
      )}
      {shown.length === 0 ? (
        <div className="placeholder">
          <span>{t("ui.overlay.catalog_no_matches")}</span>
          <span className="faint">
            {t("ui.module_catalog.no_matches_hint")}
          </span>
        </div>
      ) : (
        <div className="module_catalog_grid">
          {shown.map((kind) => (
            <CatalogCard
              key={kind.key}
              kind={kind}
              isAdded={choice.added.includes(kind.key)}
              isBusy={busyKey === kind.key}
              onToggle={() => void toggle(kind)}
            />
          ))}
        </div>
      )}
    </DialogFrame>
  );
}

interface CatalogCardProps {
  kind: OverlayKindView;
  isAdded: boolean;
  isBusy: boolean;
  onToggle: () => void;
}

function CatalogCard({ kind, isAdded, isBusy, onToggle }: CatalogCardProps) {
  const isLocked = kind.is_enabled;
  const isChecked = isAdded || isLocked;
  const summary = kindSummary(kind.key);
  const technology = kindTechnology(kind.key);
  return (
    <label
      className={`module_catalog_card ${isChecked ? "module_catalog_card--on" : ""}`}
    >
      <input
        type="checkbox"
        className="module_catalog_check"
        checked={isChecked}
        disabled={isLocked || isBusy}
        onChange={onToggle}
      />
      {isLocked && (
        <span className="module_catalog_state badge">
          {t("ui.overlay.catalog_enabled")}
        </span>
      )}
      <span className="module_catalog_icon">
        <Icon name={kindIcon(kind.key)} size={22} />
      </span>
      <span className="module_catalog_name">{kindTitle(kind)}</span>
      {summary !== null && (
        <span className="module_catalog_line">{summary}</span>
      )}
      {technology !== null && (
        <span className="module_catalog_tag badge">
          {technologyWord(technology)}
        </span>
      )}
    </label>
  );
}

/** The ways in in the filters' order, a way no filter names last. */
function catalogOrder(kinds: OverlayKindView[]): OverlayKindView[] {
  const ordered = KIND_TECHNOLOGIES.flatMap((technology) =>
    technology.keys.flatMap((key) => kinds.filter((kind) => kind.key === key)),
  );
  return [...ordered, ...kinds.filter((kind) => !ordered.includes(kind))];
}

/** Whether a card's name or line holds the typed text. */
function matchesSearch(kind: OverlayKindView, search: string): boolean {
  const needle = search.trim().toLowerCase();
  if (needle === "") {
    return true;
  }
  return [kindTitle(kind), kindSummary(kind.key) ?? ""].some((text) =>
    text.toLowerCase().includes(needle),
  );
}
