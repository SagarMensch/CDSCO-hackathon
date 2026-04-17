"use client";

import { useAuthStore } from "@/stores/auth";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

export default function SettingsPage() {
  const { fullName, role, userId } = useAuthStore();

  return (
    <div className="space-y-6">
      <h2 className="text-2xl font-bold">Settings</h2>

      <Card>
        <CardHeader>
          <CardTitle>Profile</CardTitle>
        </CardHeader>
        <CardContent className="space-y-3">
          <div className="text-sm">
            <span className="font-medium">Name:</span> {fullName}
          </div>
          <div className="text-sm">
            <span className="font-medium">Role:</span> {role}
          </div>
          <div className="text-sm">
            <span className="font-medium">User ID:</span> {userId}
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
