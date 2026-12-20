
import {
  Activity,
  IndianRupee,
  ShoppingCart,
  Users
} from "lucide-react";

import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis
} from "recharts";

import { Link } from "react-router-dom";

import KpiCard from "../components/KpiCard";
import useFetch from "../hooks/useFetch";
import { useDataset } from "../contexts/DatasetContext";




const currency = new Intl.NumberFormat("en-IN", {
  style: "currency",
  currency: "INR",
  maximumFractionDigits: 0
});

function Dashboard() {
  const { activeDatasetId } = useDataset();
  const { data, loading, error } = useFetch(
    "/analytics/overview",
    { dataset_id: activeDatasetId },
    Boolean(activeDatasetId)
  );
  
  const health = useFetch("/health");

  const stats = [
    {
      title: "Gross Revenue",
      value: data ? currency.format(data.gross_revenue) : "—",
      description: "Total sales revenue",
      icon: IndianRupee
    },
    {
      title: "Total Orders",
      value: data ? data.total_orders.toLocaleString("en-IN") : "—",
      description: "Unique invoices",
      icon: ShoppingCart
    },
    {
      title: "Total Customers",
      value: data ? data.unique_customers.toLocaleString("en-IN") : "—",
      description: "Identified customers",
      icon: Users
    },
    {
      title: "Average Order Value",
      value: data ? currency.format(data.aov) : "—",
      description: "Revenue per order",
      icon: Activity
    }
  ];

  return (
    <div>
      {/* Page Header */}
      <header className="mb-10 flex flex-wrap items-center justify-between gap-4">
        <div>
          <p className="text-xs uppercase tracking-[0.2em] text-platinum-muted">
            Workspace / Overview
          </p>

          <h1 className="mt-3 text-3xl font-semibold tracking-tight">
            Command Center
          </h1>

          <p className="mt-2 text-sm text-platinum-muted">
            Retail intelligence and business performance.
          </p>
        </div>

        <div className="flex items-center gap-2 rounded-lg border border-obsidian-border bg-obsidian-card px-4 py-2 text-sm">
          <span
            className={`h-2 w-2 rounded-full ${
              health.data?.db === "connected"
                ? "bg-status-success"
                : "bg-status-danger"
            }`}
          />
          {health.loading
            ? "Checking..."
            : health.data?.db === "connected"
              ? "System Online"
              : "System Unavailable"}
        </div>
      </header>

      {/* Loading and Error States */}
      {loading && (
        <p className="mb-5 text-sm text-platinum-muted">
          Loading analytics...
        </p>
      )}

      {error && (
        <div className="mb-5 rounded-lg border border-red-500/30 bg-red-500/10 p-4 text-sm text-red-300">
          Analytics unavailable: {error}
        </div>
      )}

      {/* KPI Cards */}
      <section className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {stats.map((item) => (
          <KpiCard
            key={item.title}
            {...item}
          />
        ))}
      </section>

      {/* Charts and Assistant */}
      <section className="mt-6 grid grid-cols-1 gap-5 xl:grid-cols-3">

        {/* Revenue Chart */}
        <div className="panel p-6 xl:col-span-2">
          <div className="mb-6">
            <h2 className="section-title">
              Revenue Intelligence
            </h2>

            <p className="mt-1 text-xs text-platinum-muted">
              Monthly gross revenue
            </p>
          </div>

          <div className="h-72">
            {!loading && !error && data?.monthly_series?.length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={data.monthly_series}>
                  <CartesianGrid
                    stroke="#34363B"
                    strokeDasharray="3 3"
                    vertical={false}
                  />

                  <XAxis
                    dataKey="month"
                    stroke="#A1A1AA"
                    tick={{ fill: "#A1A1AA", fontSize: 11 }}
                    axisLine={false}
                    tickLine={false}
                  />

                  <YAxis
                    stroke="#A1A1AA"
                    tick={{ fill: "#A1A1AA", fontSize: 11 }}
                    axisLine={false}
                    tickLine={false}
                    tickFormatter={(value) =>
                      `₹${(value / 1000).toFixed(0)}k`
                    }
                  />

                  <Tooltip
                    contentStyle={{
                      backgroundColor: "#202124",
                      border: "1px solid #484A4E",
                      borderRadius: "8px",
                      color: "#F4F4F5"
                    }}
                    formatter={(value) => [
                      currency.format(value),
                      "Revenue"
                    ]}
                  />

                  <Line
                    type="monotone"
                    dataKey="revenue"
                    stroke="#BFC2C7"
                    strokeWidth={2.5}
                    dot={{ r: 3, fill: "#E2E4E8" }}
                    activeDot={{ r: 6 }}
                  />
                </LineChart>
              </ResponsiveContainer>
            ) : (
              !loading && !error && (
                <div className="flex h-full items-center justify-center text-sm text-platinum-muted">
                  No monthly revenue data available.
                </div>
              )
            )}
          </div>
        </div>

        {/* AI Assistant Panel */}
        <div className="panel flex flex-col justify-between p-6">
          <div>
            <h2 className="section-title">
              AI Intelligence
            </h2>

            <div className="mt-10 text-center">
              <Activity
                size={36}
                className="mx-auto text-platinum"
              />

              <h3 className="mt-5 font-medium">
                CommerceIQ Assistant
              </h3>

              <p className="mt-2 text-sm text-platinum-muted">
                Ask questions about retail performance,
                customers and inventory.
              </p>
            </div>
          </div>

          <Link
            to="/assistant"
            className="mt-8 rounded-lg border border-obsidian-border bg-obsidian-elevated px-4 py-3 text-center text-sm transition-colors hover:border-platinum-muted"
          >
            Open AI Assistant →
          </Link>
        </div>

      </section>

      <footer className="mt-10 border-t border-obsidian-border pt-5 text-xs text-platinum-muted">
        CommerceIQ · AI-Powered Retail Intelligence
      </footer>
    </div>
  );
}

export default Dashboard;
