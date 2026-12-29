import { useCallback, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useMutation } from '@tanstack/react-query'
import { AlertTriangle, Camera, Sparkles, Upload } from 'lucide-react'
import { Card, CardContent } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Spinner } from '@/components/ui/spinner'
import { predictionService } from '@/services/predictionService'
import { extractErrorMessage } from '@/services/apiClient'
import type { PredictionResult } from '@/types'

export default function LandmarkRecognizePage() {
  const navigate = useNavigate()
  const [previewUrl, setPreviewUrl] = useState<string | null>(null)
  const [file, setFile] = useState<File | null>(null)
  const [isDragging, setIsDragging] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [result, setResult] = useState<PredictionResult | null>(null)

  const handleFile = useCallback((selected: File | undefined) => {
    if (!selected) return
    if (!['image/jpeg', 'image/jpg', 'image/png', 'image/webp'].includes(selected.type)) {
      setError('Please upload a JPG, PNG, or WEBP image.')
      return
    }
    setError(null)
    setResult(null)
    setFile(selected)
    setPreviewUrl(URL.createObjectURL(selected))
  }, [])

  const recognizeMutation = useMutation({
    mutationFn: () => predictionService.recognize(file!),
    onSuccess: (res) => {
      setResult(res.data.data)
      setError(null)
    },
    onError: (err) => setError(extractErrorMessage(err)),
  })

  return (
    <div className="mx-auto max-w-3xl px-4 py-10 sm:px-6 lg:px-8">
      <div className="mb-8 text-center">
        <Camera className="mx-auto mb-3 size-10 text-primary" />
        <h1 className="text-3xl font-bold">AI Landmark Recognition</h1>
        <p className="mt-2 text-muted-foreground">
          Upload a photo of a monument and our EfficientNetB0 classifier (96.3% test accuracy across 24 Indian
          landmarks) will identify it and pull up everything you need to know.
        </p>
      </div>

      <Card
        className={`border-2 border-dashed transition-colors ${isDragging ? 'border-primary bg-primary/5' : 'border-border'}`}
        onDragOver={(e) => {
          e.preventDefault()
          setIsDragging(true)
        }}
        onDragLeave={() => setIsDragging(false)}
        onDrop={(e) => {
          e.preventDefault()
          setIsDragging(false)
          handleFile(e.dataTransfer.files[0])
        }}
      >
        <CardContent className="flex flex-col items-center gap-4 p-12 text-center">
          {previewUrl ? (
            <img src={previewUrl} alt="Preview" className="max-h-72 rounded-lg object-contain" />
          ) : (
            <>
              <Upload className="size-10 text-muted-foreground" />
              <p className="text-sm text-muted-foreground">Drag & drop an image here, or click below to browse</p>
            </>
          )}

          <label>
            <input
              type="file"
              accept="image/jpeg,image/jpg,image/png,image/webp"
              className="hidden"
              onChange={(e) => handleFile(e.target.files?.[0])}
            />
            <Button variant="outline" asChild>
              <span>{previewUrl ? 'Choose a different image' : 'Browse files'}</span>
            </Button>
          </label>
          {file && <p className="text-xs text-muted-foreground">{file.name}</p>}
        </CardContent>
      </Card>

      {error && (
        <Card className="mt-6 border-destructive/40 bg-destructive/5">
          <CardContent className="flex items-start gap-3 p-5">
            <AlertTriangle className="mt-0.5 size-5 shrink-0 text-destructive" />
            <p className="text-sm">{error}</p>
          </CardContent>
        </Card>
      )}

      {result && (
        <Card className="mt-6">
          <CardContent className="p-6">
            {result.confident ? (
              <>
                <div className="mb-3 flex items-center gap-2">
                  <Sparkles className="size-5 text-primary" />
                  <h2 className="text-xl font-semibold">{result.prediction.predicted_landmark_name}</h2>
                  <Badge>{Math.round(result.prediction.confidence * 100)}% confident</Badge>
                </div>
                <p className="mb-4 text-sm text-muted-foreground">
                  Identified in {result.prediction.inference_time_ms.toFixed(0)}ms using {result.prediction.model_version}
                </p>
                {result.landmark && (
                  <Button onClick={() => navigate(`/landmarks/${result.landmark!.id}`)}>
                    View full landmark details
                  </Button>
                )}
              </>
            ) : (
              <>
                <div className="mb-2 flex items-center gap-2">
                  <AlertTriangle className="size-5 text-muted-foreground" />
                  <h2 className="text-lg font-semibold">{result.message ?? 'Unable to identify confidently.'}</h2>
                </div>
                <p className="mb-3 text-sm text-muted-foreground">Closest guesses:</p>
              </>
            )}
            <ul className="mt-3 space-y-1 text-sm text-muted-foreground">
              {result.prediction.top_k_predictions.slice(0, 5).map((p) => (
                <li key={p.class_label} className="flex justify-between">
                  <span>{p.class_label}</span>
                  <span>{(p.confidence * 100).toFixed(1)}%</span>
                </li>
              ))}
            </ul>
          </CardContent>
        </Card>
      )}

      <Button
        className="mt-6 w-full"
        size="lg"
        disabled={!file || recognizeMutation.isPending}
        onClick={() => recognizeMutation.mutate()}
      >
        {recognizeMutation.isPending ? (
          <Spinner className="mr-1 size-4" />
        ) : (
          <Sparkles className="mr-1 size-4" />
        )}
        {recognizeMutation.isPending ? 'Analyzing…' : 'Analyze image'}
      </Button>
    </div>
  )
}
