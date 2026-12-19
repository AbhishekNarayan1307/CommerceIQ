
function KpiCard({ title, value, description, icon: Icon }) {
  return (
    <div className="panel p-5 transition-colors hover:border-platinum-muted/40">

      <div className="flex items-center justify-between">
        <p className="text-sm text-platinum-muted">
          {title}
        </p>

        {Icon && (
          <Icon size={19} className="text-platinum" />
        )}
      </div>

      <h3 className="mt-5 text-2xl font-semibold text-white">
        {value}
      </h3>

      <p className="mt-2 text-xs text-platinum-muted">
        {description}
      </p>

    </div>
  );
}

export default KpiCard;
