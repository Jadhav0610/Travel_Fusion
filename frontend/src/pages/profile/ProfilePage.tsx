import { useState } from 'react'
import { useMutation, useQuery } from '@tanstack/react-query'
import { User as UserIcon, Heart, MapPin, Lock } from 'lucide-react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Avatar, AvatarFallback } from '@/components/ui/avatar'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Button } from '@/components/ui/button'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { Spinner } from '@/components/ui/spinner'
import { useAuth } from '@/contexts/AuthContext'
import { userService } from '@/services/userService'
import { authService } from '@/services/authService'
import { favoriteService } from '@/services/favoriteService'
import { extractErrorMessage } from '@/services/apiClient'

export default function ProfilePage() {
  const { user, refreshUser } = useAuth()
  const [name, setName] = useState(user?.name ?? '')
  const [phone, setPhone] = useState(user?.phone_number ?? '')
  const [currentPassword, setCurrentPassword] = useState('')
  const [newPassword, setNewPassword] = useState('')
  const [profileMsg, setProfileMsg] = useState<string | null>(null)
  const [passwordMsg, setPasswordMsg] = useState<string | null>(null)

  const { data: favoritesData } = useQuery({ queryKey: ['favorites'], queryFn: () => favoriteService.list() })
  const { data: historyData } = useQuery({ queryKey: ['history'], queryFn: () => userService.getHistory() })

  const profileMutation = useMutation({
    mutationFn: () => userService.updateProfile({ name, phone_number: phone }),
    onSuccess: () => {
      setProfileMsg('Profile updated')
      refreshUser()
    },
    onError: (err) => setProfileMsg(extractErrorMessage(err)),
  })

  const passwordMutation = useMutation({
    mutationFn: () => authService.changePassword(currentPassword, newPassword),
    onSuccess: () => {
      setPasswordMsg('Password changed')
      setCurrentPassword('')
      setNewPassword('')
    },
    onError: (err) => setPasswordMsg(extractErrorMessage(err)),
  })

  if (!user) return null

  return (
    <div className="mx-auto max-w-3xl px-4 py-10 sm:px-6 lg:px-8">
      <div className="mb-8 flex items-center gap-4">
        <Avatar className="size-16">
          <AvatarFallback className="text-xl">{user.name[0]?.toUpperCase()}</AvatarFallback>
        </Avatar>
        <div>
          <h1 className="text-2xl font-bold">{user.name}</h1>
          <p className="text-muted-foreground">{user.email}</p>
        </div>
      </div>

      <Tabs defaultValue="details">
        <TabsList>
          <TabsTrigger value="details"><UserIcon className="mr-1 size-3.5" /> Details</TabsTrigger>
          <TabsTrigger value="favorites"><Heart className="mr-1 size-3.5" /> Favorites</TabsTrigger>
          <TabsTrigger value="history"><MapPin className="mr-1 size-3.5" /> History</TabsTrigger>
          <TabsTrigger value="security"><Lock className="mr-1 size-3.5" /> Security</TabsTrigger>
        </TabsList>

        <TabsContent value="details" className="mt-6">
          <Card>
            <CardContent className="space-y-4 pt-6">
              <div className="space-y-1.5">
                <Label>Full name</Label>
                <Input value={name} onChange={(e) => setName(e.target.value)} />
              </div>
              <div className="space-y-1.5">
                <Label>Phone number</Label>
                <Input value={phone} onChange={(e) => setPhone(e.target.value)} />
              </div>
              {profileMsg && <p className="text-sm text-muted-foreground">{profileMsg}</p>}
              <Button onClick={() => profileMutation.mutate()} disabled={profileMutation.isPending}>
                {profileMutation.isPending && <Spinner />} Save changes
              </Button>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="favorites" className="mt-6">
          <Card>
            <CardHeader><CardTitle className="text-base">Saved Places</CardTitle></CardHeader>
            <CardContent className="space-y-2">
              {favoritesData?.data.data.length === 0 && <p className="text-sm text-muted-foreground">No favorites yet.</p>}
              {favoritesData?.data.data.map((fav) => (
                <div key={fav.id} className="flex justify-between rounded-md border border-border p-2.5 text-sm">
                  <span className="capitalize">{fav.target_type.replace('_', ' ')}</span>
                  <span className="text-muted-foreground">{fav.target_id}</span>
                </div>
              ))}
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="history" className="mt-6">
          <Card>
            <CardHeader><CardTitle className="text-base">Travel History</CardTitle></CardHeader>
            <CardContent className="space-y-2 text-sm text-muted-foreground">
              {historyData && (
                <>
                  <p>{(historyData.data.data.trips as unknown[])?.length ?? 0} trips planned</p>
                  <p>{(historyData.data.data.predictions as unknown[])?.length ?? 0} landmarks identified</p>
                  <p>{(historyData.data.data.favorites as unknown[])?.length ?? 0} places favorited</p>
                </>
              )}
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="security" className="mt-6">
          <Card>
            <CardContent className="space-y-4 pt-6">
              <div className="space-y-1.5">
                <Label>Current password</Label>
                <Input type="password" value={currentPassword} onChange={(e) => setCurrentPassword(e.target.value)} />
              </div>
              <div className="space-y-1.5">
                <Label>New password</Label>
                <Input type="password" value={newPassword} onChange={(e) => setNewPassword(e.target.value)} />
              </div>
              {passwordMsg && <p className="text-sm text-muted-foreground">{passwordMsg}</p>}
              <Button
                onClick={() => passwordMutation.mutate()}
                disabled={!currentPassword || newPassword.length < 8 || passwordMutation.isPending}
              >
                {passwordMutation.isPending && <Spinner />} Change password
              </Button>
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>
    </div>
  )
}
