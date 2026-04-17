"use client";

import { useQuery } from "@tanstack/react-query";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import api from "@/lib/api";
import { BarChart3, Shield, Target, FileText } from "lucide-react";

interface MetricItem {
  name: string;
  value: number;
  benchmark: string;
  details?: Record<string, unknown>;
}

interface EvalResults {
  classification?: { model: string; metrics: MetricItem[]; latency_ms: number };
  anonymisation?: Record<string, { value: number; details?: Record<string, unknown>; compliant?: boolean }>;
  completeness?: { model: string; metrics: MetricItem[]; latency_ms: number };
}

function MetricCard({ title, icon: Icon, metrics, color }: { title: string; icon: React.ElementType; metrics: MetricItem[]; color: string }) {
  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2 text-lg">
          <Icon className={`h-5 w-5 ${color}`} />
          {title}
        </CardTitle>
      </CardHeader>
      <CardContent>
        <div className="space-y-3">
          {metrics.map((m, i) => (
            <div key={i} className="flex items-center justify-between rounded-md border p-3">
              <div>
                <div className="text-sm font-medium">{m.name}</div>
                <div className="text-xs text-muted-foreground">Benchmark: {m.benchmark}</div>
              </div>
              <div className="text-lg font-bold">{(m.value * 100).toFixed(1)}%</div>
            </div>
          ))}
        </div>
      </CardContent>
    </Card>
  );
}

export default function EvaluationPage() {
  const { data, isLoading } = useQuery<EvalResults>({
    queryKey: ["evaluation-metrics"],
    queryFn: async () => {
      const { data } = await api.get("/api/v1/evaluation/metrics");
      return data;
    },
  });

  const { data: privacyData } = useQuery({
    queryKey: ["privacy-metrics"],
    queryFn: async () => {
      const { data } = await api.get("/api/v1/evaluation/metrics/privacy");
      return data;
    },
  });

  if (isLoading) return <div className="text-muted-foreground">Loading evaluation metrics...</div>;

  return (
    <div className="space-y-6">
      <h2 className="text-2xl font-bold flex items-center gap-2"><BarChart3 className="h-6 w-6" /> Evaluation Metrics Dashboard</h2>

      <div className="grid gap-4 md:grid-cols-2">
        {data?.classification && (
          <MetricCard title="SAE Classification" icon={Target} metrics={data.classification.metrics} color="text-blue-500" />
        )}

        {data?.completeness && (
          <MetricCard title="Completeness Assessment" icon={FileText} metrics={data.completeness.metrics} color="text-green-500" />
        )}
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2 text-lg">
            <Shield className="h-5 w-5 text-purple-500" />
            Privacy Metrics (DPDP Act 2023 Compliance)
          </CardTitle>
        </CardHeader>
        <CardContent>
          {privacyData ? (
            <div className="grid gap-4 md:grid-cols-3">
              <div className="rounded-md border p-4 text-center">
                <div className="text-3xl font-bold">{String(privacyData.k_anonymity)}</div>
                <div className="text-sm text-muted-foreground">k-Anonymity</div>
                <Badge variant={Number(privacyData.k_anonymity) >= 5 ? "default" : "destructive"} className="mt-2">
                  {Number(privacyData.k_anonymity) >= 5 ? "Compliant" : "Violation"}
                </Badge>
              </div>
              <div className="rounded-md border p-4 text-center">
                <div className="text-3xl font-bold">{String(privacyData.l_diversity)}</div>
                <div className="text-sm text-muted-foreground">l-Diversity</div>
                <Badge variant={Number(privacyData.l_diversity) >= 2 ? "default" : "destructive"} className="mt-2">
                  {Number(privacyData.l_diversity) >= 2 ? "Compliant" : "Violation"}
                </Badge>
              </div>
              <div className="rounded-md border p-4 text-center">
                <div className="text-3xl font-bold">{Number(privacyData.t_closeness).toFixed(3)}</div>
                <div className="text-sm text-muted-foreground">t-Closeness</div>
                <Badge variant={Number(privacyData.t_closeness) <= 0.15 ? "default" : "destructive"} className="mt-2">
                  {Number(privacyData.t_closeness) <= 0.15 ? "Compliant" : "Violation"}
                </Badge>
              </div>
            </div>
          ) : (
            <p className="text-muted-foreground">Loading privacy metrics...</p>
          )}
          {privacyData?.violations?.length > 0 && (
            <div className="mt-4 rounded-md bg-destructive/10 p-3">
              <div className="font-medium text-destructive">Violations Detected:</div>
              <ul className="mt-1 list-inside list-disc text-sm">
                {(privacyData.violations as string[]).map((v, i) => (
                  <li key={i}>{v}</li>
                ))}
              </ul>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
