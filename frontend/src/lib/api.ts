const API_BASE_URL = 'http://localhost:8000';
const API_KEY = "SDASDSADWQRGHY";

export interface ApiResponse<T> {
  data?: T;
  error?: string;
}

export interface Checkin {
  id: number;
  name: string;
  channel_id: string;
  guild_id: string;
  schedule_time: string;
  post_time: string;
  created_at: string;
  updated_at: string;
}

export interface Question {
  id: number;
  checkin_id: number;
  question_text: string;
  order: number;
  created_at: string;
}

export interface User {
  id: number;
  discord_id: string;
  username: string;
  display_name: string;
  avatar_url: string;
  created_at: string;
  updated_at: string;
}

export interface Response {
  id: number;
  checkin_id: number;
  user_id: number;
  question_id: number;
  response_text: string;
  response_date: string;
  created_at: string;
  user: User;
  question: Question;
}

export interface CheckinUser {
  id: number;
  user_id: number;
  user: User;
}

export interface CheckinFull {
  id: number;
  name: string;
  channel_id: string;
  schedule_time: string;
  post_time: string;
  created_at: string;
  updated_at: string;
  users: CheckinUser[];
  questions: Question[];
}

// // ✅ Payload for creating/updating checkins
// export interface CheckinPayload {
//   name: string;
//   channel_id: string;
//   guild_id: string;
//   schedule_time: string;
//   post_time?: string;
//   user_ids: number[];
// }


// ✅ Payload for creating/updating checkins
export interface CheckinPayload {
  name: string;
  channel_id: string;
  guild_id: string;
  schedule_time: string;
  post_time?: string;
  users: {
    discord_id: string;
    username?: string;
    display_name?: string;
    avatar_url?: string;
  }[];
}


// ✅ Discord-specific interfaces
export interface DiscordGuild {
  id: string;
  name: string;
}

export interface DiscordChannel {
  id: string;
  name: string;
}

export interface DiscordMember {
  id: string;
  name: string;
}

class ApiService {
  


   private getHeaders(): Record<string, string> {
    const apiKey = localStorage.getItem('apiKey') || API_KEY;
    const token = localStorage.getItem('token'); // ✅ JWT token agar login ke baad store hai
    return {
      'Content-Type': 'application/json',
      'X-API-KEY': apiKey,
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    };
   }
  
  
   private async request<T>(endpoint: string, options: RequestInit = {}): Promise<ApiResponse<T>> {
    try {
      const response = await fetch(`${API_BASE_URL}${endpoint}`, {
        ...options,
        headers: {
          ...this.getHeaders(),
          ...(options.headers || {}),
        },
        mode: 'cors',
      });

      if (!response.ok) {
        const errorText = await response.text();
        console.error(`API Error ${response.status}: ${errorText}`);
        if (response.status === 401 || response.status === 403) {
          throw new Error('Unauthorized — invalid or missing token');
        }
        throw new Error(errorText || `API request failed with status ${response.status}`);
      }

      const data = await response.json();
      return { data };
    } catch (error) {
      console.error('Fetch error:', error);
      return { error: error instanceof Error ? error.message : 'Unknown error' };
    }
  }




  // private async request<T>(endpoint: string, options: RequestInit = {}): Promise<ApiResponse<T>> {
  //   try {
  //     const response = await fetch(`${API_BASE_URL}${endpoint}`, {
  //       ...options,
  //       headers: {
  //         ...this.getHeaders(),
  //         ...(options.headers || {}),
  //       },
  //       mode: 'cors',
  //     });

  //     if (!response.ok) {
  //       const errorText = await response.text();
  //       console.error(`API Error ${response.status}: ${errorText}`);
  //       if (response.status === 401 || response.status === 403) {
  //         throw new Error('Invalid API key');
  //       }
  //       throw new Error(errorText || `API request failed with status ${response.status}`);
  //     }

  //     const data = await response.json();
  //     return { data };
  //   } catch (error) {
  //     console.error('Fetch error:', error);
  //     return { error: error instanceof Error ? error.message : 'Unknown error' };
  //   }
  // }

  // ===== Checkins =====
  getCheckins() {
    return this.request<Checkin[]>('/checkins/');
  }

  getCheckinFull(id: number) {
    return this.request<CheckinFull>(`/checkins/${id}/full`);
  }

  createCheckin(checkin: CheckinPayload) {
    return this.request<Checkin>('/checkins/', {
      method: 'POST',
      body: JSON.stringify(checkin),
    });
  }

  updateCheckin(id: number, checkin: CheckinPayload) {
    return this.request<Checkin>(`/checkins/${id}`, {
      method: 'PUT',
      body: JSON.stringify(checkin),
    });
  }

  deleteCheckin(id: number) {
    return this.request<void>(`/checkins/${id}`, { method: 'DELETE' });
  }

  // ===== Questions =====
  getQuestions(checkinId: number) {
    return this.request<Question[]>(`/questions/?checkin_id=${checkinId}`);
  }

  createQuestion(checkinId: number, question: Omit<Question, 'id' | 'checkin_id' | 'created_at'>) {
    return this.request<Question>(`/questions/?checkin_id=${checkinId}`, {
      method: 'POST',
      body: JSON.stringify(question),
    });
  }

  updateQuestion(id: number, question: Omit<Question, 'id' | 'checkin_id' | 'created_at'>) {
    return this.request<Question>(`/questions/${id}`, {
      method: 'PUT',
      body: JSON.stringify(question),
    });
  }

  deleteQuestion(id: number) {
    return this.request<void>(`/questions/${id}`, { method: 'DELETE' });
  }

  // ===== Users =====
  getUsers() {
    return this.request<User[]>('/users/');
  }

  getUsersByCheckin(checkinId: number) {
    return this.request<User[]>(`/users/by_checkin/${checkinId}`);
  }

  createUser(user: Omit<User, 'id' | 'created_at' | 'updated_at'>) {
    return this.request<User>('/users/', {
      method: 'POST',
      body: JSON.stringify(user),
    });
  }

  updateUser(id: number, user: Omit<User, 'id' | 'created_at' | 'updated_at'>) {
    return this.request<User>(`/users/${id}`, {
      method: 'PUT',
      body: JSON.stringify(user),
    });
  }

  deleteUser(id: number) {
    return this.request<void>(`/users/${id}`, { method: 'DELETE' });
  }

  addUserToCheckin(userId: number, checkinId: number) {
    return this.request<void>('/users/add_to_checkin/', {
      method: 'POST',
      body: JSON.stringify({ user_id: userId, checkin_id: checkinId }),
    });
  }

  removeUserFromCheckin(userId: number, checkinId: number) {
    return this.request<void>(`/users/remove_from_checkin/?user_id=${userId}&checkin_id=${checkinId}`, {
      method: 'DELETE',
    });
  }

  // ===== Responses =====
  getResponses(checkinId?: number, responseDate?: string) {
    const params = new URLSearchParams();
    if (checkinId) params.append('checkin_id', checkinId.toString());
    if (responseDate) params.append('response_date', responseDate);

    return this.request<Response[]>(`/responses/?${params.toString()}`);
  }
  
  
  getGuilds() {
    return this.request<DiscordGuild[]>('/discord/guilds');
  }

  getChannels(guildId: string) {
    return this.request<DiscordChannel[]>(`/discord/guilds/${guildId}/channels`);
  }

  getMembers(guildId: string) {
    return this.request<DiscordMember[]>(`/discord/guilds/${guildId}/members`);
  }

}

export const api = new ApiService();
