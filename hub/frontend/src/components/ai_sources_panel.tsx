import { useCallback, useRef, useState } from "react";
import type { ReactNode } from "react";

import { AiAccountLoginDialog } from "./ai_account_login_dialog";
import { AiProviderDialog } from "./ai_provider_dialog";
import { AiSourceAccountRow } from "./ai_source_account_row";
import { AiSourceEngineRow } from "./ai_source_engine_row";
import { AiSourceLevelCard } from "./ai_source_level_card";
import { AiSourceProviderRow } from "./ai_source_provider_row";
import { ApplyBar } from "./apply_bar";
import { ErrorPanel } from "./error_panel";
import { Icon } from "./icon";
import { describeAccountError } from "../ai_account_errors";
import {
  isSameLevels,
  levelsOf,
  mergedLevels,
  settledLevels,
  visibleLevels,
  withLevelMoved,
  withLevelSplit,
  withSourceMoved,
  withSourcesMerged,
} from "../ai_source_levels";
import { apiPost, describeApplied } from "../api_client";
import { t, useLanguage } from "../i18n";
import { useApiResource } from "../use_api_resource";
import { HUB_EVENT_AI_USAGE } from "../use_hub_events";
import { usePolledResource } from "../use_polled_resource";
import { useRowDrag } from "../use_row_drag";
import { useTableCards } from "../use_table_cards";
import type { AiSourceLevel } from "../ai_source_levels";
import type { RowDrag } from "../use_row_drag";
import type {
  AiEngineProviderView,
  AiEngineProvidersResponse,
  AiProviderView,
  AiProvidersResponse,
  ApplyResult,
  CliproxyApiAccountsResponse,
} from "../api_types";

import "./ai_sources_panel.css";

/**
 * The Sources panel of the AI page: every account, stored provider and
 * machine's engine the gateway serves from, level by level.
 *
 * The accounts come first and the providers and engines after them, and no
 * drag and no merge crosses the two. The order, the levels and the
 * providers' switches are a draft the apply bar commits. A sign-in, a
 * provider's record, a pause, a quota read and a delete write at once.
 */

const ACCOUNTS_PATH = "/hub/ai/gateway/account";
const PROVIDERS_PATH = "/hub/ai";
const ENGINES_PATH = "/hub/ai/engine";
// What moves the engine rows: the hub saying the gateway's providers or its
// served list changed.
const ENGINE_INVALIDATE_ON = [{ type: HUB_EVENT_AI_USAGE }];

/** The table's columns but the actions: the grip, the number, a name of 20
 * letters inside a merged level, the kind's part, the status cell's padding
 * and the borders, then the status lines. */
const TABLE_COLUMNS = {
  fixedPx: 712,
  linesSelector: ".ai_source_status",
};

type SourceKind = "account" | "provider";

/** The provider dialog while it is open: an edit, or an add for null. */
interface ProviderDialogState {
  initial: AiProviderView | null;
}

/** The id of a machine's engine in the order. */
function engineId(provider: AiEngineProviderView): string {
  return `${provider.module}:${provider.device_id}`;
}

interface AiSourcesPanelProps {
  /** Whether the gateway runs an older set of providers than the stored. */
  isServingStale: boolean;
  /** Called once the gateway has been reloaded from the stored providers. */
  onApplied: () => void;
}

export function AiSourcesPanel({
  isServingStale,
  onApplied,
}: AiSourcesPanelProps) {
  // Redrawn when the panel's language changes.
  useLanguage();
  const accounts =
    usePolledResource<CliproxyApiAccountsResponse>(ACCOUNTS_PATH);
  const providers = useApiResource<AiProvidersResponse>(PROVIDERS_PATH);
  const engines = useApiResource<AiEngineProvidersResponse>(ENGINES_PATH, {
    invalidateOn: ENGINE_INVALIDATE_ON,
  });
  // The levels as edited, null while they follow the saved ones.
  const [accountDraft, setAccountDraft] = useState<AiSourceLevel[] | null>(
    null,
  );
  const [providerDraft, setProviderDraft] = useState<AiSourceLevel[] | null>(
    null,
  );
  // The switches moved and not applied yet, by provider id.
  const [switchDraft, setSwitchDraft] = useState<Record<string, boolean>>({});
  // The rows ticked for a merge, null while none is being picked.
  const [ticked, setTicked] = useState<string[] | null>(null);
  const [isSigningIn, setIsSigningIn] = useState(false);
  const [providerDialog, setProviderDialog] =
    useState<ProviderDialogState | null>(null);
  const [isBusy, setIsBusy] = useState(false);
  const [applyError, setApplyError] = useState<string | null>(null);
  const [applyNotice, setApplyNotice] = useState<string | null>(null);
  const boxRef = useRef<HTMLDivElement>(null);
  const isCards = useTableCards(boxRef, ".ai_source_actions", TABLE_COLUMNS);

  const accountRows = accounts.data?.accounts ?? [];
  const loginKinds = accounts.data?.login_kinds ?? [];
  const storedRows = providers.data?.providers ?? [];
  const engineRows = engines.data?.providers ?? [];
  const savedOrder = providers.data?.order ?? [];

  const accountIds = accountRows.map((account) => account.name);
  const storedIds = storedRows.map((provider) => provider.id);
  const engineIds = engineRows.map(engineId);
  // An engine not serving now keeps its place in the order and has no row.
  const providerRowIds = [...engineIds, ...storedIds];
  const knownIds = [...new Set([...savedOrder, ...providerRowIds])];

  const savedAccounts = settledLevels(
    levelsOf(accountIds, accounts.data?.merged_levels ?? []),
    accountIds,
  );
  const savedProviders = settledLevels(
    levelsOf(savedOrder, providers.data?.merged_levels ?? []),
    knownIds,
    engineIds,
  );
  const accountLevels = settledLevels(
    accountDraft ?? savedAccounts,
    accountIds,
  );
  const providerLevels = settledLevels(
    providerDraft ?? savedProviders,
    knownIds,
    engineIds,
  );
  const shownProviders = visibleLevels(providerLevels, providerRowIds);

  const changedSwitches = storedRows.filter(
    (provider) =>
      (switchDraft[provider.id] ?? provider.is_enabled) !== provider.is_enabled,
  );
  const isAccountsDirty = !isSameLevels(accountLevels, savedAccounts);
  const isOrderDirty = !isSameLevels(providerLevels, savedProviders);
  const isProvidersDirty = isOrderDirty || changedSwitches.length > 0;
  const hasDrafts = isAccountsDirty || isProvidersDirty;

  const isMerging = ticked !== null;
  const tickedIds = (ticked ?? []).filter(
    (id) => accountIds.includes(id) || providerRowIds.includes(id),
  );
  const firstTicked = tickedIds[0];
  const tickedKind: SourceKind | null =
    firstTicked === undefined
      ? null
      : accountIds.includes(firstTicked)
        ? "account"
        : "provider";
  const isEditable = !isMerging && !isBusy;

  const accountDrag = useRowDrag(levelKeys(accountLevels), (from, to) => {
    editAccounts(
      withLevelMoved(
        accountLevels,
        accountLevels[from]?.[0] ?? "",
        accountLevels[to]?.[0] ?? "",
      ),
    );
  });
  const providerDrag = useRowDrag(levelKeys(shownProviders), (from, to) => {
    editProviders(
      withLevelMoved(
        providerLevels,
        shownProviders[from]?.[0] ?? "",
        shownProviders[to]?.[0] ?? "",
      ),
    );
  });

  const editAccounts = (levels: AiSourceLevel[]) => {
    setAccountDraft(isSameLevels(levels, savedAccounts) ? null : levels);
    setApplyNotice(null);
  };

  const editProviders = (levels: AiSourceLevel[]) => {
    setProviderDraft(isSameLevels(levels, savedProviders) ? null : levels);
    setApplyNotice(null);
  };

  const { reload: reloadAccounts } = accounts;
  const handleSignedIn = useCallback(() => {
    setIsSigningIn(false);
    reloadAccounts();
  }, [reloadAccounts]);

  const foldProviders = (
    change: (list: AiProviderView[]) => AiProviderView[],
  ) => {
    if (providers.data !== null) {
      providers.setData({
        ...providers.data,
        providers: change(providers.data.providers),
      });
    }
  };

  const handleProviderSaved = (saved: AiProviderView) => {
    foldProviders((list) =>
      list.some((provider) => provider.id === saved.id)
        ? list.map((provider) => (provider.id === saved.id ? saved : provider))
        : [...list, saved],
    );
    setProviderDialog(null);
  };

  const handleProviderDeleted = (providerId: string) => {
    if (providers.data !== null) {
      providers.setData({
        ...providers.data,
        providers: storedRows.filter((provider) => provider.id !== providerId),
        order: savedOrder.filter((id) => id !== providerId),
      });
    }
  };

  const handleMerge = () => {
    if (tickedKind === "account") {
      editAccounts(withSourcesMerged(accountLevels, tickedIds));
    } else {
      editProviders(withSourcesMerged(providerLevels, tickedIds));
    }
    setTicked(null);
  };

  const handleTick = (id: string, isTicked: boolean) => {
    setTicked(
      isTicked ? [...tickedIds, id] : tickedIds.filter((held) => held !== id),
    );
  };

  const applyAccounts = async () => {
    accounts.setData(
      await apiPost<CliproxyApiAccountsResponse>(
        "/hub/ai/gateway/account/order/set",
        {
          names: accountLevels.flat(),
          merged_levels: mergedLevels(accountLevels),
        },
      ),
    );
    setAccountDraft(null);
  };

  const applyProviders = async (): Promise<ApplyResult> => {
    for (const provider of changedSwitches) {
      await apiPost<AiProviderView>("/hub/ai/provider/set", {
        provider_id: provider.id,
        is_enabled: switchDraft[provider.id],
      });
    }
    const order = providerLevels.flat();
    const merged = mergedLevels(providerLevels);
    if (isOrderDirty) {
      await apiPost("/hub/ai/provider/order/set", {
        provider_ids: order,
        merged_levels: merged,
      });
    }
    const result = await apiPost<ApplyResult>("/hub/ai/gateway/apply");
    if (providers.data !== null) {
      providers.setData({
        ...providers.data,
        providers: storedRows.map((provider) => ({
          ...provider,
          is_enabled: switchDraft[provider.id] ?? provider.is_enabled,
        })),
        order,
        merged_levels: merged,
      });
    }
    setProviderDraft(null);
    setSwitchDraft({});
    return result;
  };

  const handleApply = async () => {
    setIsBusy(true);
    setApplyError(null);
    setApplyNotice(null);
    try {
      if (isAccountsDirty) {
        await applyAccounts();
      }
      if (isProvidersDirty || isServingStale) {
        setApplyNotice(describeApplied(await applyProviders()));
        providers.reload();
        onApplied();
      } else {
        setApplyNotice(t("ui.api.applied"));
      }
    } catch (cause: unknown) {
      setApplyError(describeAccountError(cause));
    } finally {
      setIsBusy(false);
    }
  };

  const handleReset = () => {
    setAccountDraft(null);
    setProviderDraft(null);
    setSwitchDraft({});
    setApplyError(null);
    setApplyNotice(null);
  };

  const nameOf = (id: string): string => {
    const account = accountRows.find((entry) => entry.name === id);
    const engine = engineRows.find((entry) => engineId(entry) === id);
    const provider = storedRows.find((entry) => entry.id === id);
    return account?.email ?? engine?.name ?? provider?.name ?? id;
  };

  const renderRow = (id: string, grip: ReactNode): ReactNode => {
    const account = accountRows.find((entry) => entry.name === id);
    if (account !== undefined) {
      return (
        <AiSourceAccountRow
          value={account}
          grip={grip}
          isBusy={isBusy}
          onChanged={accounts.setData}
        />
      );
    }
    const engine = engineRows.find((entry) => engineId(entry) === id);
    if (engine !== undefined) {
      return <AiSourceEngineRow value={engine} grip={grip} />;
    }
    const provider = storedRows.find((entry) => entry.id === id);
    return provider === undefined ? null : (
      <AiSourceProviderRow
        value={provider}
        isEnabled={switchDraft[id] ?? provider.is_enabled}
        grip={grip}
        isBusy={isBusy}
        onToggle={(isEnabled) => {
          setSwitchDraft((draft) => ({ ...draft, [id]: isEnabled }));
          setApplyNotice(null);
        }}
        onEdit={() => {
          setProviderDialog({ initial: provider });
        }}
        onDeleted={() => {
          handleProviderDeleted(id);
        }}
      />
    );
  };

  const renderLevels = (
    kind: SourceKind,
    levels: AiSourceLevel[],
    drag: RowDrag,
    firstNumber: number,
    allLevels: AiSourceLevel[],
    onEdit: (levels: AiSourceLevel[]) => void,
  ) =>
    levels.map((ids, index) => {
      const key = ids[0] ?? "";
      return (
        <AiSourceLevelCard
          key={key}
          number={firstNumber + index}
          ids={ids}
          levelRef={(node) => {
            drag.register(key, node);
          }}
          isEditable={isEditable}
          isReorderable={isEditable && levels.length > 1}
          isDragging={drag.isDragging(key)}
          shiftY={drag.shiftOf(index)}
          grip={drag.gripOf(key)}
          ticks={
            isMerging
              ? {
                  isTicked: (id) => tickedIds.includes(id),
                  isDisabled: tickedKind !== null && tickedKind !== kind,
                  onTick: handleTick,
                }
              : null
          }
          nameOf={nameOf}
          renderRow={renderRow}
          onMoveInside={(fromId, toId) => {
            onEdit(withSourceMoved(allLevels, fromId, toId));
          }}
          onSplit={() => {
            onEdit(withLevelSplit(allLevels, key));
          }}
        />
      );
    });

  const isLoading =
    (accounts.data === null && accounts.error === null) ||
    (providers.data === null && providers.error === null);
  const rowCount = accountIds.length + providerRowIds.length;
  const isReloadPending = isProvidersDirty || isServingStale;

  return (
    <section
      className={`settings_group ${hasDrafts ? "settings_group--dirty" : ""}`}
    >
      <div className="settings_group_title ai_sources_head">
        <h2>{t("ui.ai.sources_title")}</h2>
        <div
          className={`ai_sources_buttons ${isMerging ? "ai_sources_buttons--merging" : ""}`}
        >
          {isMerging ? (
            <>
              <button
                type="button"
                className="button"
                onClick={() => {
                  setTicked(null);
                }}
              >
                <Icon name="close" size={14} />
                {t("ui.ai.merge_cancel")}
              </button>
              <button
                type="button"
                className="button"
                disabled={tickedIds.length < 2}
                onClick={handleMerge}
              >
                <Icon name="check" size={14} />
                {t("ui.ai.merge_done")}
              </button>
            </>
          ) : (
            <button
              type="button"
              className="button"
              disabled={isBusy || rowCount < 2}
              onClick={() => {
                setTicked([]);
              }}
            >
              <Icon name="link" size={14} />
              {t("ui.ai.merge_levels")}
            </button>
          )}
          <button
            type="button"
            className="button"
            disabled={isMerging || loginKinds.length === 0}
            title={
              accounts.data !== null && loginKinds.length === 0
                ? t("ui.ai.no_login_kinds")
                : undefined
            }
            onClick={() => {
              setIsSigningIn(true);
            }}
          >
            <Icon name="plus" size={14} />
            {t("ui.ai.add_account")}
          </button>
          <button
            type="button"
            className="button"
            disabled={isMerging || providers.data === null}
            onClick={() => {
              setProviderDialog({ initial: null });
            }}
          >
            <Icon name="plus" size={14} />
            {t("ui.ai.add_provider")}
          </button>
        </div>
      </div>

      {accounts.error !== null && (
        <ErrorPanel message={accounts.error} onRetry={accounts.reload} />
      )}
      {providers.error !== null && (
        <ErrorPanel message={providers.error} onRetry={providers.reload} />
      )}

      {isLoading ? (
        <div className="skeleton" style={{ height: 240 }} />
      ) : rowCount === 0 ? (
        <div className="placeholder">
          <span>{t("ui.ai.sources_empty")}</span>
          <span className="faint">{t("ui.ai.sources_empty_hint")}</span>
        </div>
      ) : (
        <div
          ref={boxRef}
          className={`ai_sources_box ${isCards ? "ai_sources_box--cards" : ""}`}
        >
          <div
            className={`ai_sources_list ${accountDrag.isActive || providerDrag.isActive ? "ai_sources_list--sorting" : ""}`}
          >
            {renderLevels(
              "account",
              accountLevels,
              accountDrag,
              1,
              accountLevels,
              editAccounts,
            )}
            {renderLevels(
              "provider",
              shownProviders,
              providerDrag,
              accountLevels.length + 1,
              providerLevels,
              editProviders,
            )}
          </div>
        </div>
      )}

      <ApplyBar
        isDirty={hasDrafts || isServingStale}
        hasChanges={hasDrafts}
        isBusy={isBusy}
        label={t("ui.ai.sources_apply")}
        hint={hasDrafts ? undefined : t("ui.ai.sources_apply_stale_hint")}
        warning={isReloadPending ? t("ui.ai.sources_apply_warning") : undefined}
        error={applyError}
        notice={applyNotice}
        onReset={handleReset}
        onApply={() => void handleApply()}
      />

      {isSigningIn && (
        <AiAccountLoginDialog
          kinds={loginKinds}
          onSignedIn={handleSignedIn}
          onDismiss={() => {
            setIsSigningIn(false);
          }}
        />
      )}
      {providerDialog !== null && (
        <AiProviderDialog
          vendors={providers.data?.vendors ?? []}
          initial={providerDialog.initial ?? undefined}
          onSaved={handleProviderSaved}
          onCancel={() => {
            setProviderDialog(null);
          }}
        />
      )}
    </section>
  );
}

/** The key each level is drawn and dragged by: its first row's id. */
function levelKeys(levels: AiSourceLevel[]): string[] {
  return levels.map((level) => level[0] ?? "");
}
