"use client";

import { useState } from "react";
import { useMutation } from "@tanstack/react-query";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import api from "@/lib/api";
import type { QueryResponse } from "@/types";
import { Search, AlertCircle } from "lucide-react";

export default function QueryPage() {
  const [question, setQuestion] = useState("");
  const [result, setResult] = useState<QueryResponse | null>(null);

  const queryMutation = useMutation({
    mutationFn: async (q: string) => {
      const { data } = await api.post("/api/v1/query", { question: q });
      return data as QueryResponse;
    },
    onSuccess: (data) => {
      setResult(data);
    },
  });

  function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (question.trim()) {
      queryMutation.mutate(question);
    }
  }

  return (
    <div className="space-y-6">
      <h2 className="text-2xl font-bold">AI Regulatory Query</h2>

      <Card>
        <CardContent className="p-6">
          <form onSubmit={handleSubmit} className="flex gap-2">
            <Input
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              placeholder="Ask a regulatory question... e.g., Show all SAEs for Drug X with causality probable or higher"
              className="flex-1"
            />
            <Button type="submit" disabled={queryMutation.isPending}>
              <Search className="mr-2 h-4 w-4" />
              {queryMutation.isPending ? "Searching..." : "Ask"}
            </Button>
          </form>
        </CardContent>
      </Card>

      {result && (
        <div className="space-y-4">
          <Card>
            <CardHeader>
              <div className="flex items-center justify-between">
                <CardTitle>Answer</CardTitle>
                <div className="flex items-center gap-2">
                  <Badge variant={result.confidence >= 0.75 ? "default" : "destructive"}>
                    Confidence: {(result.confidence * 100).toFixed(0)}%
                  </Badge>
                  {result.requires_review && (
                    <Badge variant="destructive" className="flex items-center gap-1">
                      <AlertCircle className="h-3 w-3" />
                      Requires Review
                    </Badge>
                  )}
                </div>
              </div>
            </CardHeader>
            <CardContent>
              <p className="whitespace-pre-wrap">{result.answer}</p>
            </CardContent>
          </Card>

          {result.sources.length > 0 && (
            <Card>
              <CardHeader>
                <CardTitle className="text-lg">Sources</CardTitle>
              </CardHeader>
              <CardContent className="space-y-2">
                {result.sources.map((source, i) => (
                  <div key={i} className="rounded-md border p-3">
                    <div className="mb-1 text-xs text-muted-foreground">
                      {source.section_title && `Section: ${source.section_title}`}
                      {source.page_no && ` | Page: ${source.page_no}`}
                      {" | Score: "}
                      {(source.score * 100).toFixed(1)}%
                    </div>
                    <p className="text-sm">{source.content_snippet}</p>
                  </div>
                ))}
              </CardContent>
            </Card>
          )}
        </div>
      )}
    </div>
  );
}
