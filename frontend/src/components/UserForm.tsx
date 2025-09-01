import { useState, useEffect } from "react";
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { useToast } from "@/hooks/use-toast";
import { api, User } from "@/lib/api";

type UserFormProps = {
  open: boolean;
  onClose: () => void;
  onSuccess: () => void;
  initialData?: User | null;
};

export const UserForm = ({
  open,
  onClose,
  onSuccess,
  initialData,
}: UserFormProps) => {
  const [form, setForm] = useState<Partial<User>>({});
  const [isSubmitting, setIsSubmitting] = useState(false);
  const { toast } = useToast();

  useEffect(() => {
    setForm(initialData || {});
  }, [initialData]);

  const handleChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    setForm({ ...form, [e.target.name]: e.target.value });
  };

  const handleSubmit = async () => {
    try {
      setIsSubmitting(true);
      let response;

      if (initialData) {
        response = await api.updateUser(
          initialData.id,
          form as Omit<User, "id" | "created_at" | "updated_at">
        );
      } else {
        response = await api.createUser(
          form as Omit<User, "id" | "created_at" | "updated_at">
        );
      }

      if (response.error) throw new Error(response.error);

      toast({
        title: "Success",
        description: initialData ? "User updated" : "User created",
      });

      onSuccess();
      onClose();
    } catch (error) {
      toast({
        title: "Error",
        description:
          error instanceof Error ? error.message : "Failed to save user",
        variant: "destructive",
      });
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <Dialog open={open} onOpenChange={onClose}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>{initialData ? "Edit User" : "Add User"}</DialogTitle>
        </DialogHeader>
        <div className="space-y-4">
          <Input
            name="discord_id"
            placeholder="Discord ID"
            value={form.discord_id || ""}
            onChange={handleChange}
          />
          <Input
            name="username"
            placeholder="Username"
            value={form.username || ""}
            onChange={handleChange}
          />
          <Input
            name="display_name"
            placeholder="Display Name"
            value={form.display_name || ""}
            onChange={handleChange}
          />
          <Input
            name="avatar_url"
            placeholder="Avatar URL"
            value={form.avatar_url || ""}
            onChange={handleChange}
          />
          <Button
            onClick={handleSubmit}
            disabled={isSubmitting}
            className="w-full"
          >
            {isSubmitting ? "Saving..." : "Save"}
          </Button>
        </div>
      </DialogContent>
    </Dialog>
  );
};
