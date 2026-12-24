import type {
  ContactInquiryInput,
  NewsletterSubscriptionInput,
} from "@/types/forms";

export interface StoredNewsletterEntry extends NewsletterSubscriptionInput {
  id: string;
  createdAt: string;
}

export interface StoredContactInquiry extends ContactInquiryInput {
  id: string;
  createdAt: string;
}

// Almacenamiento temporal en memoria durante Fase 1 (se reemplaza por INSERT a BD en Fase 2)
const memoryNewsletter: StoredNewsletterEntry[] = [];
const memoryInquiries: StoredContactInquiry[] = [];

export async function saveNewsletterSubscription(
  input: NewsletterSubscriptionInput
): Promise<{ alreadySubscribed: boolean; entry: StoredNewsletterEntry }> {
  const normalizedEmail = input.email.trim().toLowerCase();
  const existing = memoryNewsletter.find((e) => e.email === normalizedEmail);

  if (existing) {
    return { alreadySubscribed: true, entry: existing };
  }

  const entry: StoredNewsletterEntry = {
    id: crypto.randomUUID(),
    email: normalizedEmail,
    source: input.source ?? "home-footer",
    createdAt: new Date().toISOString(),
  };

  memoryNewsletter.push(entry);
  return { alreadySubscribed: false, entry };
}

export async function saveContactInquiry(
  input: ContactInquiryInput
): Promise<StoredContactInquiry> {
  const entry: StoredContactInquiry = {
    ...input,
    id: crypto.randomUUID(),
    createdAt: new Date().toISOString(),
  };

  memoryInquiries.push(entry);
  return entry;
}
