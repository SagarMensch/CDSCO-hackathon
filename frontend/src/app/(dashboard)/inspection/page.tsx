"use client";

import { useState } from "react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Badge } from "@/components/ui/badge";
import api from "@/lib/api";
import { ClipboardList, Upload } from "lucide-react";

export default function InspectionPage() {
  const [rawText, setRawText] = useState("");
  const [result, setResult] = useState<Record<string, unknown> | null>(null);
  const [loading, setLoading] = useState(false);

  async function handleGenerate() {
    setLoading(true);
    try {
      const formData = new FormData();
      formData.append("raw_text", rawText);
      formData.append("inspection_type", "manufacturing");
      formData.append("site_name", "Test Facility");
      formData.append("inspector_name", "CDSCO Inspector");
      formData.append("inspection_date", new Date().toISOString().split("T")[0]);
      const { data } = await api.post("/api/v1/inspection/generate-report", formData, {
        headers: { "Content-Type": "multipart/form-data" },
      });
      setResult(data);
    } finally {
      setLoading(false);
    }
  }

  function loadSampleData() {
    setRawText(`Observation 1: Documentation
The batch record for Batch No. BN-2024-0142 was found to have unsigned entries in the in-process control section.

Observation 2: Equipment
HPLC instrument QC-HPLC-008 was found to be past its calibration due date. 12 batches were tested during the out-of-calibration period. This is a non-compliance with Schedule M Rule 14.

Observation 3: Facility
The HVAC system in the Granulation Area showed differential pressure of 8 Pa, below the minimum requirement of 15 Pa.

Observation 4: Production
It was observed that the dispensing of API was done without second person verification as required by SOP-PROD-008.

Observation 5: Quality Control
OOS investigation report OOS-2024-0023 was closed without root cause identification. The CAPA does not address the potential equipment cause.

Observation 6: Storage
Cold storage unit CS-02 had a temperature excursion of 2.8°C on 28 Jan 2024. The deviation was not reported within the 24-hour window.

Observation 7: Personnel
Three newly joined operators were working without completing mandatory GMP training.

Observation 8: General
New eBRS system validation was satisfactory but audit trail was not enabled for first 15 days.`);
  }

  function getSeverityColor(severity: string) {
    const map: Record<string, string> = { CRITICAL: "bg-red-100 text-red-800", MAJOR: "bg-yellow-100 text-yellow-800", MINOR: "bg-green-100 text-green-800" };
    return map[severity] || "bg-gray-100 text-gray-800";
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h2 className="text-2xl font-bold">Inspection Report Generation</h2>
        <Button variant="outline" onClick={loadSampleData}>Load Sample Data</Button>
      </div>

      <Card>
        <CardContent className="p-6">
          <Label htmlFor="rawText">Raw Inspection Notes (or upload scanned image)</Label>
          <textarea
            id="rawText"
            className="mt-2 w-full rounded-md border border-input bg-background px-3 py-2 text-sm focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
            rows={8}
            value={rawText}
            onChange={(e) => setRawText(e.target.value)}
            placeholder="Paste raw inspection notes or handwritten observations..."
          />
          <div className="mt-3 flex gap-2">
            <Button onClick={handleGenerate} disabled={loading || !rawText}>
              <ClipboardList className="mr-2 h-4 w-4" />
              {loading ? "Generating..." : "Generate Standardised Report"}
            </Button>
            <label>
              <Button variant="outline" asChild>
                <span><Upload className="mr-2 h-4 w-4" />Upload Scanned Image</span>
              </Button>
              <input type="file" className="hidden" accept="image/*,.pdf" />
            </label>
          </div>
        </CardContent>
      </Card>

      {result && (
        <div className="space-y-4">
          <Card>
            <CardHeader>
              <div className="flex items-center justify-between">
                <CardTitle>Standardised Inspection Report</CardTitle>
                <Badge variant={String(result.overall_compliance) === "COMPLIANT" ? "default" : "destructive"}>
                  {String(result.overall_compliance)}
                </Badge>
              </div>
            </CardHeader>
            <CardContent>
              <div className="mb-4 text-sm text-muted-foreground">
                Site: {String(result.site_name)} | Inspector: {String(result.inspector_name)} | Date: {String(result.inspection_date)}
              </div>
              <p className="whitespace-pre-wrap text-sm">{String(result.summary)}</p>
            </CardContent>
          </Card>

          {(result.observations as Record<string, unknown>[])?.map((obs, i) => (
            <Card key={i}>
              <CardContent className="p-4">
                <div className="flex items-start justify-between">
                  <div className="flex-1">
                    <div className="mb-1 text-xs text-muted-foreground">{String(obs.category)}</div>
                    <p className="text-sm">{String(obs.observation_text)}</p>
                    {obs.clause_reference && (
                      <div className="mt-1 text-xs text-muted-foreground">Reference: {String(obs.clause_reference)}</div>
                    )}
                    {obs.corrective_action && (
                      <div className="mt-2 rounded-md bg-muted p-2 text-xs">
                        <span className="font-medium">CAPA:</span> {String(obs.corrective_action)}
                      </div>
                    )}
                  </div>
                  <Badge className={getSeverityColor(String(obs.severity))}>{String(obs.severity)}</Badge>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
