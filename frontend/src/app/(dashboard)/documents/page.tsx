"use client";

import { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Input } from "@/components/ui/input";
import api from "@/lib/api";
import type { DocumentListResponse, DocumentStatus } from "@/types";
import { getStatusBadgeColor, formatDateTime } from "@/lib/utils";
import { Upload, Search } from "lucide-react";

export default function DocumentsPage() {
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState("");
  const queryClient = useQueryClient();

  const { data, isLoading } = useQuery<DocumentListResponse>({
    queryKey: ["documents", page],
    queryFn: async () => {
      const { data } = await api.get("/api/v1/documents", { params: { page, page_size: 20 } });
      return data;
    },
  });

  const uploadMutation = useMutation({
    mutationFn: async (formData: FormData) => {
      const { data } = await api.post("/api/v1/documents/ingest", formData, {
        headers: { "Content-Type": "multipart/form-data" },
      });
      return data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["documents"] });
    },
  });

  function handleUpload(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;
    const formData = new FormData();
    formData.append("file", file);
    formData.append("doc_type", "NDA");
    formData.append("submission_id", `SUB-${Date.now()}`);
    uploadMutation.mutate(formData);
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h2 className="text-2xl font-bold">Documents</h2>
        <label>
          <Button variant="default" asChild>
            <span>
              <Upload className="mr-2 h-4 w-4" />
              Upload Document
            </span>
          </Button>
          <input type="file" className="hidden" accept=".pdf,.docx,.xlsx" onChange={handleUpload} />
        </label>
      </div>

      <div className="flex items-center gap-2">
        <Search className="h-4 w-4 text-muted-foreground" />
        <Input
          placeholder="Search by submission ID or drug name..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          className="max-w-sm"
        />
      </div>

      {isLoading ? (
        <div className="text-muted-foreground">Loading documents...</div>
      ) : (
        <div className="space-y-3">
          {data?.documents?.map((doc: DocumentStatus) => (
            <Card key={doc.id}>
              <CardContent className="flex items-center justify-between p-4">
                <div>
                  <div className="font-medium">{doc.submission_id}</div>
                  <div className="text-sm text-muted-foreground">
                    {doc.doc_type} {doc.drug_name ? `— ${doc.drug_name}` : ""}
                  </div>
                </div>
                <div className="flex items-center gap-4">
                  <div className="text-sm">
                    Completeness:{" "}
                    <span className={doc.completeness_score ? "font-semibold" : "text-muted-foreground"}>
                      {doc.completeness_score ? `${(doc.completeness_score * 100).toFixed(0)}%` : "Pending"}
                    </span>
                  </div>
                  <Badge className={getStatusBadgeColor(doc.status)}>{doc.status}</Badge>
                  <div className="text-xs text-muted-foreground">{formatDateTime(doc.created_at)}</div>
                </div>
              </CardContent>
            </Card>
          ))}
          {data?.documents?.length === 0 && <p className="text-muted-foreground">No documents found.</p>}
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
