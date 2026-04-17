"use client";

import { useQuery } from "@tanstack/react-query";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import api from "@/lib/api";
import type { OfficerSummary } from "@/types";
import { FileText, AlertTriangle, CheckCircle, TrendingUp } from "lucide-react";

export default function DashboardPage() {
  const { data, isLoading } = useQuery<OfficerSummary>({
    queryKey: ["officer-summary"],
    queryFn: async () => {
      const { data } = await api.get("/api/v1/dashboard/officer-summary");
      return data;
    },
  });

  if (isLoading) {
    return <div className="text-muted-foreground">Loading dashboard...</div>;
  }

  return (
    <div className="space-y-6">
      <h2 className="text-2xl font-bold">Officer Dashboard</h2>

      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Pending Review</CardTitle>
            <FileText className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{data?.pending_review ?? 0}</div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Incomplete Docs</CardTitle>
            <CheckCircle className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{data?.incomplete_docs ?? 0}</div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">SAE Signals</CardTitle>
            <AlertTriangle className="h-4 w-4 text-destructive" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-destructive">{data?.sae_signals ?? 0}</div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Avg Completeness</CardTitle>
            <TrendingUp className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">
              {data?.avg_completeness != null ? `${(data.avg_completeness * 100).toFixed(1)}%` : "N/A"}
            </div>
          </CardContent>
        </Card>
      </div>

      <div className="grid gap-4 md:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle className="text-lg">Signal Alerts</CardTitle>
          </CardHeader>
          <CardContent>
            {data?.signal_alerts?.length ? (
              <ul className="space-y-2">
                {data.signal_alerts.map((alert, i) => (
                  <li key={i} className="flex items-center justify-between rounded-md border p-3">
                    <span className="text-sm font-medium">{String(alert.drug_name)}</span>
                    <Badge variant="destructive">PRR: {String(alert.prr)}</Badge>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="text-sm text-muted-foreground">No active signals</p>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-lg">Recent Activity</CardTitle>
          </CardHeader>
          <CardContent>
            {data?.recent_activity?.length ? (
              <ul className="space-y-2">
                {data.recent_activity.map((activity, i) => (
                  <li key={i} className="flex items-center justify-between rounded-md border p-3">
                    <span className="text-sm">{String(activity.submission_id)}</span>
                    <Badge>{String(activity.status)}</Badge>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="text-sm text-muted-foreground">No recent activity</p>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
