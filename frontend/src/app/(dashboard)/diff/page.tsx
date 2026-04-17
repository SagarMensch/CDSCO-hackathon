"use client";

import { useState } from "react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import api from "@/lib/api";
import type { DiffResponse } from "@/types";
import { GitCompare } from "lucide-react";

export default function DiffPage() {
  const [v1Id, setV1Id] = useState("");
  const [v2Id, setV2Id] = useState("");
  const [result, setResult] = useState<DiffResponse | null>(null);
  const [loading, setLoading] = useState(false);

  async function handleDiff() {
    if (!v1Id.trim() || !v2Id.trim()) return;
    setLoading(true);
    try {
      const { data } = await api.post("/api/v1/diff", { doc_v1_id: v1Id, doc_v2_id: v2Id });
      setResult(data);
    } finally {
      setLoading(false);
    }
  }

  function getSignificanceColor(significance: string) {
    const map: Record<string, string> = {
      HIGH: "bg-red-100 text-red-800",
      MEDIUM: "bg-yellow-100 text-yellow-800",
      LOW: "bg-green-100 text-green-800",
    };
    return map[significance] || "bg-gray-100 text-gray-800";
  }

  return (
    <div className="space-y-6">
      <h2 className="text-2xl font-bold">Version Diff</h2>

      <Card>
        <CardContent className="p-6">
          <div className="flex items-end gap-4">
            <div className="flex-1">
              <label className="mb-1 block text-sm font-medium">Document V1 ID</label>
              <Input value={v1Id} onChange={(e) => setV1Id(e.target.value)} placeholder="Enter first document ID..." />
            </div>
            <GitCompare className="mb-2 h-5 w-5 text-muted-foreground" />
            <div className="flex-1">
              <label className="mb-1 block text-sm font-medium">Document V2 ID</label>
              <Input value={v2Id} onChange={(e) => setV2Id(e.target.value)} placeholder="Enter second document ID..." />
            </div>
            <Button onClick={handleDiff} disabled={loading}>
              {loading ? "Comparing..." : "Compare"}
            </Button>
          </div>
        </CardContent>
      </Card>

      {result && (
        <div className="space-y-4">
          <Card>
            <CardHeader>
              <div className="flex items-center justify-between">
                <CardTitle>Summary</CardTitle>
                {result.critical_changes && (
                  <Badge variant="destructive">Critical Changes Detected</Badge>
                )}
              </div>
            </CardHeader>
            <CardContent>
              <p className="whitespace-pre-wrap text-sm">{result.summary}</p>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle className="text-lg">Changed Sections</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="space-y-2">
                {result.changed_sections.map((section, i) => (
                  <div key={i} className="flex items-center justify-between rounded-md border p-3">
                    <div>
                      <span className="font-medium">{section.section}</span>
                      <span className="ml-2 text-sm text-muted-foreground">{section.change_type}</span>
                    </div>
                    <Badge className={getSignificanceColor(section.significance)}>
                      {section.significance}
                    </Badge>
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>

          {result.diff_html && (
            <Card>
              <CardHeader>
                <CardTitle className="text-lg">Line-by-Line Diff</CardTitle>
              </CardHeader>
              <CardContent>
                <div dangerouslySetInnerHTML={{ __html: result.diff_html }} />
              </CardContent>
            </Card>
          )}
        </div>
      )}
    </div>
  );
}
