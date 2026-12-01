import { ArrowRight } from "lucide-react";
export function PanelTitle({
  title,
  sub,
  onClick,
}: {
  title: string;
  sub: string;
  onClick: () => void;
}) {
  return (
    <div className="panel-head">
      <div>
        <h2>{title}</h2>
        <p>{sub}</p>
      </div>
      <button className="view-all" onClick={onClick}>
        View all <ArrowRight size={14} />
      </button>
    </div>
  );
}
