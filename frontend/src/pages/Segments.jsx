
import {
  PieChart,
  Pie,
  Cell,
  ResponsiveContainer,
  Tooltip,
  Legend,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid
} from "recharts";

import { Users, Crown, Activity } from "lucide-react";
import { useDataset } from "../contexts/DatasetContext";
import useFetch from "../hooks/useFetch";


const SEGMENT_COLORS = [
  "#E2E4E8",
  "#AEB4BD",
  "#7D8793",
  "#505965"
];

const currency = new Intl.NumberFormat("en-IN", {
  style: "currency",
  currency: "INR",
  maximumFractionDigits: 0
});

function Segments() {
  const { activeDatasetId } = useDataset();
  const { data, loading, error } = useFetch(
    "/customers/segments",
    { dataset_id: activeDatasetId },
    Boolean(activeDatasetId)
  );

  const segments = data?.segments || [];

  const totalCustomers = segments.reduce(
    (sum, segment) => sum + segment.count,
    0
  );

  const averageMonetary = totalCustomers
    ? segments.reduce(
        (sum, segment) =>
          sum + segment.avg_monetary * segment.count,
        0
      ) / totalCustomers
    : 0;

  return (
    <div>
      <header className="mb-10">
        <p className="text-xs uppercase tracking-[0.2em] text-platinum-muted">
          Workspace / Customer Intelligence
        </p>

        <h1 className="mt-3 text-3xl font-semibold">
          Customer Segmentation
        </h1>

        <p className="mt-2 text-sm text-platinum-muted">
          Understand customer behaviour through RFM and K-Means.
        </p>
      </header>

      {loading && (
        <p className="mb-5 text-sm text-platinum-muted">
          Loading customer segments...
        </p>
      )}

      {error && (
        <div className="mb-5 rounded-lg border border-red-500/30 bg-red-500/10 p-4 text-sm text-red-300">
          Unable to load segments: {error}
        </div>
      )}

      {!loading && !error && (
        <>
          {/* Summary Cards */}
          <section className="grid grid-cols-1 gap-4 sm:grid-cols-3">

            <div className="panel p-5">
              <Users className="text-platinum" size={21} />

              <p className="mt-4 text-sm text-platinum-muted">
                Total Customers
              </p>

              <h2 className="mt-2 text-2xl font-semibold">
                {totalCustomers.toLocaleString("en-IN")}
              </h2>
            </div>

            <div className="panel p-5">
              <Crown className="text-platinum" size={21} />

              <p className="mt-4 text-sm text-platinum-muted">
                Customer Segments
              </p>

              <h2 className="mt-2 text-2xl font-semibold">
                {segments.length}
              </h2>
            </div>

            <div className="panel p-5">
              <Activity className="text-platinum" size={21} />

              <p className="mt-4 text-sm text-platinum-muted">
                Weighted Average Spend
              </p>

              <h2 className="mt-2 text-2xl font-semibold">
                {currency.format(averageMonetary)}
              </h2>
            </div>

          </section>

          {/* Charts */}
          {segments.length > 0 ? (
            <section className="mt-6 grid grid-cols-1 gap-5 xl:grid-cols-2">

              {/* Distribution Chart */}
              <div className="panel p-6">
                <h2 className="section-title">
                  Customer Distribution
                </h2>

                <p className="mt-1 text-xs text-platinum-muted">
                  Customers across RFM segments
                </p>

                <div className="mt-5 h-80">
                  <ResponsiveContainer width="100%" height="100%">
                    <PieChart>
                      <Pie
                        data={segments}
                        dataKey="count"
                        nameKey="label"
                        cx="50%"
                        cy="45%"
                        innerRadius={65}
                        outerRadius={105}
                        paddingAngle={3}
                      >
                        {segments.map((segment, index) => (
                          <Cell
                            key={segment.label}
                            fill={SEGMENT_COLORS[index % SEGMENT_COLORS.length]}
                          />
                        ))}
                      </Pie>

                      <Tooltip
                        contentStyle={{
                          backgroundColor: "#202124",
                          border: "1px solid #484A4E",
                          borderRadius: "8px",
                          color: "#F4F4F5"
                        }}
                      />

                      <Legend
                        formatter={(value) => (
                          <span className="text-xs text-platinum-muted">
                            {value}
                          </span>
                        )}
                      />
                    </PieChart>
                  </ResponsiveContainer>
                </div>
              </div>

              {/* Monetary Comparison */}
              <div className="panel p-6">
                <h2 className="section-title">
                  Segment Value Comparison
                </h2>

                <p className="mt-1 text-xs text-platinum-muted">
                  Average monetary value per segment
                </p>

                <div className="mt-5 h-80">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart
                      data={segments}
                      layout="vertical"
                      margin={{ left: 15, right: 25 }}
                    >
                      <CartesianGrid
                        stroke="#34363B"
                        strokeDasharray="3 3"
                        horizontal={false}
                      />

                      <XAxis
                        type="number"
                        stroke="#A1A1AA"
                        tick={{ fill: "#A1A1AA", fontSize: 11 }}
                      />

                      <YAxis
                        type="category"
                        dataKey="label"
                        width={115}
                        stroke="#A1A1AA"
                        tick={{ fill: "#BFC2C7", fontSize: 11 }}
                      />

                      <Tooltip
                        formatter={(value) => [
                          currency.format(value),
                          "Average Spend"
                        ]}
                        contentStyle={{
                          backgroundColor: "#202124",
                          border: "1px solid #484A4E",
                          borderRadius: "8px",
                          color: "#F4F4F5"
                        }}
                      />

                      <Bar
                        dataKey="avg_monetary"
                        fill="#BFC2C7"
                        radius={[0, 5, 5, 0]}
                      />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>

            </section>
          ) : (
            <div className="panel mt-6 p-8 text-center text-sm text-platinum-muted">
              No customer segments found.
            </div>
          )}

          {/* Segment Details */}
          <section className="panel mt-6 overflow-hidden">
            <div className="border-b border-obsidian-border p-6">
              <h2 className="section-title">
                Segment Performance
              </h2>

              <p className="mt-1 text-xs text-platinum-muted">
                Detailed RFM metrics for each customer group
              </p>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead className="bg-obsidian-elevated text-xs uppercase text-platinum-muted">
                  <tr>
                    <th className="px-5 py-4">Segment</th>
                    <th className="px-5 py-4">Customers</th>
                    <th className="px-5 py-4">Avg. Recency</th>
                    <th className="px-5 py-4">Avg. Frequency</th>
                    <th className="px-5 py-4">Avg. Monetary</th>
                  </tr>
                </thead>

                <tbody>
                  {segments.map((segment) => (
                    <tr
                      key={segment.label}
                      className="border-t border-obsidian-border hover:bg-obsidian-elevated/50"
                    >
                      <td className="px-5 py-4 font-medium">
                        {segment.label}
                      </td>

                      <td className="px-5 py-4">
                        {segment.count.toLocaleString("en-IN")}
                      </td>

                      <td className="px-5 py-4 text-platinum-muted">
                        {segment.avg_recency.toFixed(2)} days
                      </td>

                      <td className="px-5 py-4 text-platinum-muted">
                        {segment.avg_frequency.toFixed(2)}
                      </td>

                      <td className="px-5 py-4">
                        {currency.format(segment.avg_monetary)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        </>
      )}
    </div>
  );
}

export default Segments;
