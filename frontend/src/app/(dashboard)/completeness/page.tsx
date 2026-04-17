"use client";

import { useState } from "react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import api from "@/lib/api";
import type { CompletenessCheck } from "@/types";
import { CheckCircle, XCircle, AlertTriangle } from "lucide-react";

export default function CompletenessPage() {
  const [docId, setDocId] = useState("");
  const [result, setResult] = useState<CompletenessCheck | null>(null);
  const [loading, setLoading] = useState(false);

  async function handleCheck() {
    if (!docId.trim()) return;
    setLoading(true);
    try {
      const { data } = await api.post(`/api/v1/completeness/${docId}/check`);
      setResult(data);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="space-y-6">
      <h2 className="text-2xl font-bold">Completeness Assessment</h2>

      <Card>
        <CardContent className="p-6">
          <div className="flex gap-2">
            <Input
              value={docId}
              onChange={(e) => setDocId(e.target.value)}
              placeholder="Enter Document ID..."
            />
            <Button onClick={handleCheck} disabled={loading}>
              {loading ? "Checking..." : "Check Completeness"}
            </Button>
          </div>
        </CardContent>
      </Card>

      {result && (
        <div className="space-y-4">
          <Card>
            <CardHeader>
              <div className="flex items-center justify-between">
                <CardTitle>Completeness Score</CardTitle>
                <Badge variant={result.score >= 0.9 ? "default" : result.score >= 0.7 ? "secondary" : "destructive"}>
                  {(result.score * 100).toFixed(1)}%
                </Badge>
              </div>
            </CardHeader>
            <CardContent>
              <div className="h-4 w-full rounded-full bg-muted">
                <div
                  className="h-4 rounded-full bg-primary transition-all"
                  style={{ width: `${result.score * 100}%` }}
                />
              </div>
              <p className="mt-2 text-sm text-muted-foreground">
                Recommendation: <span className="font-semibold">{result.recommendation}</span>
              </p>
            </CardContent>
          </Card>

          {result.missing.length > 0 && (
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2 text-lg">
                  <XCircle className="h-5 w-5 text-destructive" />
                  Missing Fields ({result.missing.length})
                </CardTitle>
              </CardHeader>
              <CardContent>
                <ul className="space-y-2">
                  {result.missing.map((field, i) => (
                    <li key={i} className="flex items-center justify-between rounded-md border p-3">
                      <span className="text-sm">{String((field as Record<string, unknown>).field)}</span>
                      <Badge variant="destructive">{String((field as Record<string, unknown>).severity)}</Badge>
                    </li>
                  ))}
                </ul>
              </CardContent>
            </Card>
          )}

          {result.flagged.length > 0 && (
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2 text-lg">
                  <AlertTriangle className="h-5 w-5 text-yellow-500" />
                  Flagged Fields ({result.flagged.length})
                </CardTitle>
              </CardHeader>
              <CardContent>
                <ul className="space-y-2">
                  {result.flagged.map((field, i) => (
                    <li key={i} className="flex items-center justify-between rounded-md border p-3">
                      <span className="text-sm">{String((field as Record<string, unknown>).field)}</span>
                      <Badge variant="secondary">{String((field as Record<string, unknown>).severity)}</Badge>
                    </li>
                  ))}
                </ul>
              </CardContent>
            </Card>
          )}
        </div>
      )}
    </div>
  );
}
