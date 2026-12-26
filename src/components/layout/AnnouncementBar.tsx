import { siteConfig } from "@/config/site";

export function AnnouncementBar() {
  return (
    <div className="bg-[#141414] text-white text-[12px] sm:text-[12.5px] tracking-[0.01em]">
      <div className="container-site h-9 flex items-center justify-center sm:justify-between gap-4">
        <div className="flex items-center gap-4 sm:gap-6 truncate">
          {siteConfig.announcement.messages.map((msg) => (
            <span key={msg} className="whitespace-nowrap text-white/95">
              {msg}
            </span>
          ))}
        </div>

        <div className="hidden sm:flex items-center gap-4 text-white/90">
          <a
            href={siteConfig.social.instagram}
            target="_blank"
            rel="noopener noreferrer"
            aria-label="Instagram"
            className="hover:text-white transition-opacity hover:opacity-80"
          >
            <svg
              className="w-[14px] h-[14px]"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="1.8"
              strokeLinecap="round"
              strokeLinejoin="round"
            >
              <rect width="20" height="20" x="2" y="2" rx="5" ry="5" />
              <path d="M16 11.37A4 4 0 1 1 12.63 8 4 4 0 0 1 16 11.37z" />
              <line x1="17.5" x2="17.51" y1="6.5" y2="6.5" />
            </svg>
          </a>
          <a
            href={siteConfig.social.facebook}
            target="_blank"
            rel="noopener noreferrer"
            aria-label="Facebook"
            className="hover:text-white transition-opacity hover:opacity-80"
          >
            <svg
              className="w-[14px] h-[14px]"
              viewBox="0 0 24 24"
              fill="currentColor"
            >
              <path d="M14 13.5h2.5l1-4H14v-2c0-1.03 0-2 2-2h1.5V2.14c-.326-.043-1.557-.14-2.857-.14C11.928 2 10 3.657 10 6.7v2.8H7v4h3V22h4v-8.5z" />
            </svg>
          </a>
          <a
            href={siteConfig.social.tiktok}
            target="_blank"
            rel="noopener noreferrer"
            aria-label="TikTok"
            className="hover:text-white transition-opacity hover:opacity-80"
          >
            <svg
              className="w-[14px] h-[14px]"
              viewBox="0 0 24 24"
              fill="currentColor"
            >
              <path d="M19.59 6.69a4.83 4.83 0 0 1-3.77-4.25V2h-3.45v13.67a2.89 2.89 0 0 1-2.88 2.5 2.89 2.89 0 0 1-2.89-2.89 2.89 2.89 0 0 1 2.89-2.89c.28 0 .54.04.79.1v-3.5a6.37 6.37 0 0 0-.79-.05A6.34 6.34 0 0 0 3.15 15a6.34 6.34 0 0 0 6.34 6.34 6.34 6.34 0 0 0 6.34-6.34V8.81a8.28 8.28 0 0 0 4.76 1.5V6.86a4.84 4.84 0 0 1-1-.17Z" />
            </svg>
          </a>
          <a
            href={siteConfig.social.pinterest}
            target="_blank"
            rel="noopener noreferrer"
            aria-label="Pinterest"
            className="hover:text-white transition-opacity hover:opacity-80"
          >
            <svg
              className="w-[14px] h-[14px]"
              viewBox="0 0 24 24"
              fill="currentColor"
            >
              <path d="M12.017 2C6.486 2 2 6.486 2 12.017c0 4.242 2.636 7.868 6.357 9.318-.088-.791-.167-2.005.035-2.868.182-.78 1.172-4.97 1.172-4.97s-.299-.6-.299-1.486c0-1.39.806-2.428 1.81-2.428.853 0 1.265.64 1.265 1.408 0 .858-.546 2.14-.828 3.33-.236.995.5 1.807 1.48 1.807 1.778 0 3.144-1.874 3.144-4.58 0-2.393-1.72-4.068-4.176-4.068-2.845 0-4.516 2.135-4.516 4.34 0 .859.331 1.781.745 2.281a.3.3 0 0 1 .069.288l-.278 1.133c-.044.183-.145.223-.335.134-1.249-.581-2.03-2.407-2.03-3.874 0-3.154 2.292-6.052 6.608-6.052 3.469 0 6.165 2.473 6.165 5.776 0 3.447-2.173 6.22-5.19 6.22-1.013 0-1.966-.527-2.292-1.148l-.623 2.378c-.226.869-.835 1.958-1.244 2.621.937.29 1.931.446 2.962.446 5.531 0 10.017-4.486 10.017-10.017C22.034 6.486 17.548 2 12.017 2Z" />
            </svg>
          </a>
        </div>
      </div>
    </div>
  );
}
