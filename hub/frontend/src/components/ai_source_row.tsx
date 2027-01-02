import type { ReactNode } from "react";

/**
 * The cells every row of the Sources panel has, whatever its kind: the tag,
 * the name over its second line, the kind's own part, the status and the
 * actions. The slot around them lays them out (`ai_source_level_card.tsx`).
 */

interface AiSourceRowProps {
  /** The grip inside a merged level, null outside one. */
  grip: ReactNode;
  /** The service, the kind or the engine. */
  tag: string;
  name: string;
  /** The line under the name; empty for none. */
  detail: string;
  middle: ReactNode;
  status: ReactNode;
  actions: ReactNode;
  error: string | null;
}

export function AiSourceRow({
  grip,
  tag,
  name,
  detail,
  middle,
  status,
  actions,
  error,
}: AiSourceRowProps) {
  return (
    <>
      <div className="ai_source_lead">
        {grip}
        <span className="ai_source_tag">
          <span className="key_card_type">{tag}</span>
        </span>
        <span className="ai_source_identity">
          <span className="ai_source_name" title={name}>
            {name}
          </span>
          {detail.length > 0 && (
            <span className="ai_source_detail faint" title={detail}>
              {detail}
            </span>
          )}
        </span>
      </div>
      <div className="ai_source_middle">{middle}</div>
      <div className="ai_source_status">{status}</div>
      <div className="ai_source_actions">{actions}</div>
      {error !== null && (
        <span className="field_error ai_source_error">{error}</span>
      )}
    </>
  );
}
