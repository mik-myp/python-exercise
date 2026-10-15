export interface User {
  id: string;
  username: string;
}

export interface Credentials {
  username: string;
  password: string;
}

export interface Token {
  access_token: string;
  token_type: string;
}

export type BookStatus = "want" | "reading" | "finished";

export interface BookInput {
  title: string;
  author: string;
  status: BookStatus;
}

export interface Book extends BookInput {
  id: string;
}
