import { useState } from 'react'
import { useMutation, useQuery } from '@tanstack/react-query'
import { PieChart, Pie, Cell, ResponsiveContainer, Tooltip, Legend } from 'recharts'
import { Wallet, Download, Lightbulb } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Spinner } from '@/components/ui/spinner'
import { budgetService, type BudgetEstimatePayload } from '@/services/budgetService'
import { extractErrorMessage } from '@/services/apiClient'
import { downloadBlob } from '@/utils/downloadBlob'
import type { Budget } from '@/types'

const COLORS = ['#6366f1', '#22c55e', '#f59e0b', '#ec4899', '#06b6d4', '#a855f7']

export default function BudgetPlannerPage() {
  const [form, setForm] = useState<BudgetEstimatePayload>({
    destination: '',
    days: 3,
    travelers: 2,
    total_budget_inr: 20000,
  })
  const [error, setError] = useState<string | null>(null)
  const [exporting, setExporting] = useState(false)

  const mutation = useMutation({
    mutationFn: () => budgetService.estimate(form),
    onError: (err) => setError(extractErrorMessage(err)),
  })

  const { data: myBudgets } = useQuery({ queryKey: ['budgets'], queryFn: () => budgetService.listMine() })

  const budget: Budget | undefined = mutation.data?.data.data

  const chartData = budget
    ? [
        { name: 'Hotel', value: budget.hotel_cost_inr },
        { name: 'Food', value: budget.food_cost_inr },
        { name: 'Transport', value: budget.transport_cost_inr },
        { name: 'Tickets', value: budget.entry_tickets_cost_inr },
        { name: 'Shopping', value: budget.shopping_cost_inr },
        { name: 'Misc', value: budget.miscellaneous_cost_inr },
      ]
    : []

  const handleExport = async () => {
    if (!budget) return
    setExporting(true)
    try {
      const res = await budgetService.exportPdf(budget.id)
      downloadBlob(res.data, `budget-${budget.id}.pdf`)
    } finally {
      setExporting(false)
    }
  }

  return (
    <div className="mx-auto max-w-4xl px-4 py-10 sm:px-6 lg:px-8">
      <div className="mb-8 text-center">
        <Wallet className="mx-auto mb-3 size-10 text-primary" />
        <h1 className="text-3xl font-bold">Budget Planner</h1>
        <p className="mt-2 text-muted-foreground">Estimate your trip cost across hotel, food, transport, and more</p>
      </div>

      <Card className="mb-8">
        <CardContent className="space-y-4 pt-6">
          <div className="grid grid-cols-2 gap-4">
            <div className="space-y-1.5">
              <Label>Destination</Label>
              <Input value={form.destination} onChange={(e) => setForm({ ...form, destination: e.target.value })} placeholder="Goa" />
            </div>
            <div className="space-y-1.5">
              <Label>Days</Label>
              <Input type="number" min={1} value={form.days} onChange={(e) => setForm({ ...form, days: Number(e.target.value) })} />
            </div>
          </div>
          <div className="grid grid-cols-2 gap-4">
            <div className="space-y-1.5">
              <Label>Travelers</Label>
              <Input type="number" min={1} value={form.travelers} onChange={(e) => setForm({ ...form, travelers: Number(e.target.value) })} />
            </div>
            <div className="space-y-1.5">
              <Label>Total budget (INR)</Label>
              <Input type="number" min={1} value={form.total_budget_inr} onChange={(e) => setForm({ ...form, total_budget_inr: Number(e.target.value) })} />
            </div>
          </div>

          {error && <p className="text-sm text-destructive">{error}</p>}

          <Button
            className="w-full"
            disabled={!form.destination || mutation.isPending}
            onClick={() => {
              setError(null)
              mutation.mutate()
            }}
          >
            {mutation.isPending && <Spinner />}
            Estimate budget
          </Button>
        </CardContent>
      </Card>

      {budget && (
        <Card className="mb-8">
          <CardHeader className="flex flex-row items-center justify-between">
            <CardTitle>Breakdown for {budget.destination}</CardTitle>
            <Button variant="outline" size="sm" onClick={handleExport} disabled={exporting}>
              <Download className="mr-1 size-4" /> {exporting ? 'Exporting…' : 'Export PDF'}
            </Button>
          </CardHeader>
          <CardContent>
            <div className="grid gap-6 sm:grid-cols-2">
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie data={chartData} dataKey="value" nameKey="name" innerRadius={50} outerRadius={90} paddingAngle={2}>
                      {chartData.map((_, i) => (
                        <Cell key={i} fill={COLORS[i % COLORS.length]} />
                      ))}
                    </Pie>
                    <Tooltip formatter={(v) => `₹${Number(v).toLocaleString('en-IN')}`} />
                    <Legend />
                  </PieChart>
                </ResponsiveContainer>
              </div>

              <div className="space-y-2 text-sm">
                <SummaryRow label="Estimated Total" value={budget.estimated_total_cost_inr} bold />
                <SummaryRow label="Your Budget" value={budget.total_budget_inr} />
                <SummaryRow
                  label="Remaining"
                  value={budget.remaining_budget_inr}
                  className={budget.remaining_budget_inr < 0 ? 'text-destructive' : 'text-primary'}
                />

                {budget.suggestions.length > 0 && (
                  <div className="mt-4 rounded-md bg-secondary/50 p-3">
                    <p className="mb-2 flex items-center gap-1.5 text-xs font-semibold uppercase text-muted-foreground">
                      <Lightbulb className="size-3.5" /> Suggestions
                    </p>
                    <ul className="list-inside list-disc space-y-1 text-sm">
                      {budget.suggestions.map((s, i) => <li key={i}>{s}</li>)}
                    </ul>
                  </div>
                )}
              </div>
            </div>
          </CardContent>
        </Card>
      )}

      {myBudgets && myBudgets.data.data.length > 0 && (
        <div>
          <h2 className="mb-3 text-lg font-semibold">Previous estimates</h2>
          <div className="space-y-2">
            {myBudgets.data.data.map((b) => (
              <Card key={b.id}>
                <CardContent className="flex items-center justify-between p-4 text-sm">
                  <span>
                    {b.destination} — {b.days} days, {b.travelers} travelers
                  </span>
                  <span className="font-medium">₹{b.estimated_total_cost_inr.toLocaleString('en-IN')}</span>
                </CardContent>
              </Card>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}

function SummaryRow({ label, value, bold, className }: { label: string; value: number; bold?: boolean; className?: string }) {
  return (
    <div className={`flex justify-between ${bold ? 'font-semibold' : ''} ${className ?? ''}`}>
      <span>{label}</span>
      <span>₹{value.toLocaleString('en-IN')}</span>
    </div>
  )
}
