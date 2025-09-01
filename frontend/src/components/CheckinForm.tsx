import { useState, useEffect } from "react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { useToast } from "@/hooks/use-toast";
import { ArrowLeft, Save, X } from "lucide-react";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";

import {
  api,
  Checkin,
  DiscordGuild,
  DiscordChannel,
  DiscordMember,
  User,
  CheckinPayload,
} from "@/lib/api";

interface CheckinFormProps {
  checkin?: Checkin | null;
  onCancel: () => void;
  onSuccess: () => void;
}

export const CheckinForm = ({
  checkin,
  onCancel,
  onSuccess,
}: CheckinFormProps) => {
  const [formData, setFormData] = useState({
    name: "",
    channel_id: "",
    guild_id: "",
    schedule_time: "",
    post_time: "",
  });
  const [isLoading, setIsLoading] = useState(false);

  const [guilds, setGuilds] = useState<DiscordGuild[]>([]);
  const [channels, setChannels] = useState<DiscordChannel[]>([]);
  const [members, setMembers] = useState<DiscordMember[]>([]); // Discord members
  const [users, setUsers] = useState<User[]>([]); // backend users (optional for later use)

  const [selectedUsers, setSelectedUsers] = useState<string[]>([]);
  const { toast } = useToast();

  // Pre-fill form when editing
  useEffect(() => {
    if (checkin) {
      setFormData({
        name: checkin.name,
        channel_id: checkin.channel_id,
        guild_id: checkin.guild_id,
        schedule_time: checkin.schedule_time,
        post_time: checkin.post_time,
      });

      if ((checkin as any).users) {
        setSelectedUsers(
          (checkin as any).users.map((cu: any) => cu.user.discord_id.toString())
        );
      }
    }
  }, [checkin]);

  // Load guilds + backend users on mount
  useEffect(() => {
    const loadData = async () => {
      try {
        const [guildRes, userRes] = await Promise.all([
          api.getGuilds(),
          api.getUsers(),
        ]);

        if (!guildRes.error) setGuilds(guildRes.data || []);
        if (!userRes.error) setUsers(userRes.data || []);
      } catch (err) {
        console.error("Error loading guilds or users:", err);
      }
    };
    loadData();
  }, []);

  // Load channels + members when guild changes
  useEffect(() => {
    if (!formData.guild_id) return;
    const loadChannelsAndMembers = async () => {
      try {
        const [chRes, mRes] = await Promise.all([
          api.getChannels(formData.guild_id),
          api.getMembers(formData.guild_id),
        ]);
        if (!chRes.error) setChannels(chRes.data || []);
        if (!mRes.error) {
          console.log("members fetched : ", mRes.data);
          setMembers(mRes.data || []);
        }
      } catch (err) {
        console.error("Error loading channels or members:", err);
      }
    };
    loadChannelsAndMembers();
  }, [formData.guild_id]);

  // Handle form submission
  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();

    if (
      !formData.name.trim() ||
      !formData.channel_id ||
      !formData.guild_id ||
      !formData.schedule_time ||
      !formData.post_time ||
      selectedUsers.length === 0
    ) {
      toast({
        title: "Error",
        description: "Please fill in all required fields",
        variant: "destructive",
      });
      return;
    }

    try {
      setIsLoading(true);

      // ✅ Build users array for backend
      const payload: CheckinPayload = {
        ...formData,
        users: members
          .filter((m) => selectedUsers.includes(m.id))
          .map((m) => ({
            discord_id: m.id,
            username: m.name,
            display_name: m.name, // or Discord "nick"
            avatar_url: "", // add if your API provides it
          })),
      };

      let response;
      if (checkin) {
        response = await api.updateCheckin(checkin.id, payload);
      } else {
        response = await api.createCheckin(payload);
      }

      if (response.error) throw new Error(response.error);

      toast({
        title: "Success",
        description: `Check-in ${checkin ? "updated" : "created"} successfully`,
      });
      onSuccess();
    } catch (err) {
      console.error("Error during check-in creation/update:", err);
      toast({
        title: "Error",
        description: `Failed to ${checkin ? "update" : "create"} check-in`,
        variant: "destructive",
      });
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center space-x-4">
        <Button
          variant="ghost"
          size="sm"
          onClick={onCancel}
          className="text-muted-foreground hover:text-foreground"
        >
          <ArrowLeft className="w-4 h-4 mr-2" />
          Back to Check-ins
        </Button>
        <div>
          <h1 className="text-3xl font-bold text-foreground">
            {checkin ? "Edit Check-in" : "Create Check-in"}
          </h1>
          <p className="text-muted-foreground mt-2">
            {checkin
              ? "Update your check-in settings"
              : "Set up a new Discord check-in schedule"}
          </p>
        </div>
      </div>

      {/* Form */}
      <Card className="bg-card border-border max-w-2xl">
        <CardHeader>
          <CardTitle className="text-foreground">Check-in Details</CardTitle>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit} className="space-y-6">
            <div className="grid gap-6 md:grid-cols-2">
              {/* Name */}
              <div className="space-y-2">
                <Label htmlFor="name">Check-in Name *</Label>
                <Input
                  id="name"
                  name="name"
                  value={formData.name}
                  onChange={(e) =>
                    setFormData((p) => ({ ...p, name: e.target.value }))
                  }
                  disabled={isLoading}
                />
              </div>

              {/* Guild */}
              <div className="space-y-2">
                <Label htmlFor="guild_id">Discord Guild *</Label>
                <Select
                  value={formData.guild_id}
                  onValueChange={(val) =>
                    setFormData((p) => ({
                      ...p,
                      guild_id: val,
                      channel_id: "",
                    }))
                  }
                  disabled={isLoading}
                >
                  <SelectTrigger>
                    <SelectValue placeholder="Select a guild" />
                  </SelectTrigger>
                  <SelectContent>
                    {guilds.map((g) => (
                      <SelectItem key={g.id} value={g.id}>
                        {g.name}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>

              {/* Channel */}
              <div className="space-y-2">
                <Label htmlFor="channel_id">Discord Channel *</Label>
                <Select
                  value={formData.channel_id}
                  onValueChange={(val) =>
                    setFormData((p) => ({ ...p, channel_id: val }))
                  }
                  disabled={isLoading || !formData.guild_id}
                >
                  <SelectTrigger>
                    <SelectValue placeholder="Select a channel" />
                  </SelectTrigger>
                  <SelectContent>
                    {channels.map((c) => (
                      <SelectItem key={c.id} value={c.id}>
                        #{c.name}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>

              {/* Schedule Time */}
              <div className="space-y-2">
                <Label htmlFor="schedule_time">Schedule Time *</Label>
                <Input
                  id="schedule_time"
                  name="schedule_time"
                  type="time"
                  value={formData.schedule_time}
                  onChange={(e) =>
                    setFormData((p) => ({
                      ...p,
                      schedule_time: e.target.value,
                    }))
                  }
                  disabled={isLoading}
                />
              </div>

              {/* Post Time */}
              <div className="space-y-2">
                <Label htmlFor="post_time">Post Time *</Label>
                <Input
                  id="post_time"
                  name="post_time"
                  type="time"
                  value={formData.post_time}
                  onChange={(e) =>
                    setFormData((p) => ({ ...p, post_time: e.target.value }))
                  }
                  disabled={isLoading}
                />
              </div>
            </div>

            {/* Member Selection */}
            <div className="space-y-2">
              <Label>Assign Users *</Label>
              <div className="grid gap-2 max-h-60 overflow-y-auto border border-gray-200 rounded p-2">
                {members.map((m) => (
                  <label key={m.id} className="flex items-center space-x-2">
                    <input
                      type="checkbox"
                      value={m.id}
                      checked={selectedUsers.includes(m.id)}
                      onChange={(e) => {
                        const value = e.target.value;
                        if (e.target.checked) {
                          setSelectedUsers([...selectedUsers, value]);
                        } else {
                          setSelectedUsers(
                            selectedUsers.filter((id) => id !== value)
                          );
                        }
                      }}
                      disabled={isLoading}
                      className="w-4 h-4"
                    />
                    <span>{m.name}</span>
                  </label>
                ))}
              </div>
            </div>

            <div className="flex items-center space-x-3 pt-6">
              <Button type="submit" disabled={isLoading}>
                <Save className="w-4 h-4 mr-2" />
                {isLoading
                  ? "Saving..."
                  : checkin
                  ? "Update Check-in"
                  : "Create Check-in"}
              </Button>
              <Button
                type="button"
                variant="outline"
                onClick={onCancel}
                disabled={isLoading}
              >
                <X className="w-4 h-4 mr-2" />
                Cancel
              </Button>
            </div>
          </form>
        </CardContent>
      </Card>
    </div>
  );
};
