"use client";

import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import api from "@/lib/api";
import type { SAEListResponse, SAEClassification } from "@/types";
import { AlertTriangle } from "lucide-react";

export default function SAEPage() {
  const [page, setPage] = useState(1);
  const [drugFilter, setDrugFilter] = useState("");

  const { data, isLoading } = useQuery<SAEListResponse>({
    queryKey: ["sae", page, drugFilter],
    queryFn: async () => {
      const params: Record<string, unknown> = { page, page_size: 20 };
      if (drugFilter) params.drug_name = drugFilter;
      const { data } = await api.get("/api/v1/sae", { params });
      return data;
    },
  });

  function getSeverityColor(label: string | null) {
    if (!label) return "bg-gray-100 text-gray-800";
    const map: Record<string, string> = {
      DEATH: "bg-red-100 text-red-800",
      LIFE_THREATENING: "bg-red-100 text-red-800",
      HOSPITALIZATION: "bg-yellow-100 text-yellow-800",
      DISABILITY: "bg-orange-100 text-orange-800",
      CONGENITAL: "bg-purple-100 text-purple-800",
      OTHER: "bg-gray-100 text-gray-800",
    };
    return map[label] || "bg-gray-100 text-gray-800";
  }

  return (
    <div className="space-y-6">
      <h2 className="text-2xl font-bold">SAE Reports</h2>

      {isLoading ? (
        <div className="text-muted-foreground">Loading SAE reports...</div>
      ) : (
        <div className="space-y-3">
          {data?.events?.map((sae: SAEClassification) => (
            <Card key={sae.id}>
              <CardContent className="flex items-center justify-between p-4">
                <div className="flex items-center gap-4">
                  {sae.signal_detected && (
                    <AlertTriangle className="h-5 w-5 text-destructive" />
                  )}
                  <div>
                    <div className="font-medium">
                      {sae.meddra_pt || "Unclassified"} — {sae.meddra_soc || "N/A"}
                    </div>
                    <div className="text-sm text-muted-foreground">
                      Outcome: {sae.outcome || "Pending"} | Causality: {sae.causality || "Pending"}
                    </div>
                  </div>
                </div>
                <div className="flex items-center gap-3">
                  <Badge className={getSeverityColor(sae.severity_label)}>
                    {sae.severity_label || "PENDING"}
                  </Badge>
                  {sae.prr_score != null && (
                    <span className="text-xs text-muted-foreground">
                      PRR: {sae.prr_score.toFixed(2)}
                    </span>
                  )}
                  <span className="text-xs text-muted-foreground">
                    Conf: {sae.severity_confidence != null ? sae.severity_confidence.toFixed(2) : "N/A"}
                  </span>
                </div>
              </CardContent>
            </Card>
          ))}
          {data?.events?.length === 0 && <p className="text-muted-foreground">No SAE reports found.</p>}
        </div>
      )}

      {data && data.total > 20 && (
        <div className="flex justify-center gap-2">
          <Button variant="outline" disabled={page === 1} onClick={() => setPage(page - 1)}>
            Previous
          </Button>
          <Button variant="outline" disabled={page * 20 >= data.total} onClick={() => setPage(page + 1)}>
            Next
          </Button>
        </div>
      )}
    </div>
  );
}
