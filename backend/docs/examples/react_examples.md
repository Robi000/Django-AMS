# React Examples

## Auth Provider Shape

```tsx
type AuthState = {
  user: UserSummary | null;
  access: string | null;
  refresh: string | null;
};

function canAccessFinance(user: UserSummary | null) {
  return ["president", "finance", "accountant"].includes(
    user?.committee_position ?? ""
  );
}
```

## Protected Route

```tsx
function CommitteeRoute({ children }: { children: React.ReactNode }) {
  const { user } = useAuth();
  if (!user) return <Navigate to="/login" replace />;
  if (!user.is_committee_member) return <Forbidden />;
  return <>{children}</>;
}
```

Backend permissions still win. Handle `403` in API error boundaries.

## Pending Approvals Screen

```tsx
function PendingApprovals() {
  const query = useQuery({
    queryKey: ["approvals", "pending"],
    queryFn: () => api.get("/approvals/pending/").then((r) => r.data),
    refetchInterval: 30000
  });

  const vote = useMutation({
    mutationFn: (payload: VotePayload) => api.post("/approvals/vote/", payload),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["approvals"] });
      queryClient.invalidateQueries({ queryKey: ["dashboard"] });
    }
  });

  return <ApprovalTable data={query.data?.results ?? []} onVote={vote.mutate} />;
}
```

## Publication Submission Flow

```tsx
async function submitPublication(publicationId: string) {
  const response = await api.post(`/publications/${publicationId}/submit/`);
  queryClient.invalidateQueries({ queryKey: ["publications", publicationId] });
  queryClient.invalidateQueries({ queryKey: ["approvals"] });
  return response.data;
}
```

## Dashboard Query

```tsx
const executiveDashboard = useQuery({
  queryKey: ["dashboard", "executive"],
  queryFn: () => api.get("/reports/dashboard/executive/").then((r) => r.data),
  staleTime: 60_000
});
```

## Form Error Mapping

```ts
function normalizeErrors(error: unknown) {
  if (!axios.isAxiosError(error)) return { form: "Unexpected error" };
  const data = error.response?.data;
  if (data?.detail) return { form: data.detail };
  return data ?? { form: "Request failed" };
}
```
