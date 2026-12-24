export interface NewsletterSubscriptionInput {
  email: string;
  source?: string;
}

export interface ContactInquiryInput {
  name: string;
  email: string;
  phone?: string;
  projectType: "personalizado" | "mayorista" | "consulta-general";
  dimensions?: string;
  message: string;
}
