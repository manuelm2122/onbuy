import { useState } from "react";
import { Copy, Download, Hash, ImageIcon, Megaphone, UserCircle2 } from "lucide-react";
import { toast } from "sonner";
import { SOCIAL_KIT, SOCIAL_PROFILE } from "@/constants/socialKit";

const card = "bg-white border border-slate-200 rounded-lg p-4 sm:p-6 min-w-0";
const label = "text-[10px] tracking-[0.15em] uppercase text-slate-500 font-semibold";
const pill = "inline-flex items-center gap-1.5 border border-slate-300 hover:border-[#0284C7] hover:text-[#0284C7] text-slate-600 font-semibold px-3 py-1.5 rounded-full text-[11px] transition-colors shrink-0";

const copy = async (text) => {
  try {
    await navigator.clipboard.writeText(text);
    toast.success("Copiado");
  } catch {
    window.prompt("Copia el texto:", text);
  }
};

const CopyBlock = ({ id, title, text, limit }) => (
  <div className="py-3" data-testid={`social-block-${id}`}>
    <div className="flex items-center justify-between gap-3">
      <p className={label}>
        {title}
        {limit && <span className="ml-2 normal-case tracking-normal text-slate-400" data-testid={`social-count-${id}`}>{text.length} de {limit} caracteres</span>}
      </p>
      <button type="button" onClick={() => copy(text)} data-testid={`social-copy-${id}`} className={pill}><Copy size={12} /> Copiar</button>
    </div>
    <p className="text-sm text-slate-700 mt-1.5 whitespace-pre-line break-words" data-testid={`social-text-${id}`}>{text}</p>
  </div>
);

const ImageCard = ({ id, icon: Icon, title, image, note, wide }) => (
  <div className={card} data-testid={`social-${id}`}>
    <div className="flex items-center justify-between gap-3 flex-wrap">
      <h3 className="font-heading font-bold text-[#0F172A] flex items-center gap-2"><Icon size={17} className="text-[#0284C7]" /> {title}</h3>
      {image && (
        <a href={image.src} download={image.file} data-testid={`social-${id}-download`} className="inline-flex items-center gap-2 bg-[#0284C7] hover:bg-[#0EA5E9] text-white font-semibold px-4 py-2 rounded-full text-xs transition-colors">
          <Download size={14} /> Descargar ({image.size})
        </a>
      )}
    </div>
    {image && <img src={image.src} alt={title} data-testid={`social-${id}-image`} className={`mt-4 border border-slate-200 ${wide ? "w-full h-auto" : "w-40 h-40 rounded-full object-cover"}`} />}
    <p className="text-xs text-slate-500 mt-3" data-testid={`social-${id}-note`}>{note}</p>
  </div>
);

export const AdminSocial = () => {
  const [key, setKey] = useState("tiktok");
  const kit = SOCIAL_KIT[key];
  return (
    <div className="space-y-6" data-testid="admin-social">
      <div className={card}>
        <h3 className="font-heading font-bold text-[#0F172A]">Redes sociales</h3>
        <p className="text-xs text-slate-500 mt-1">Material listo para abrir el perfil de OnBuySolutions en cada red: descarga las imágenes y copia los textos.</p>
        <label htmlFor="social-network" className={`${label} block mt-4`}>Red social</label>
        <select id="social-network" value={key} onChange={(e) => setKey(e.target.value)} data-testid="social-network-select" className="mt-1 w-full sm:w-80 border border-slate-300 focus:border-[#0284C7] outline-none px-3 py-2.5 text-sm transition-colors bg-white">
          {Object.entries(SOCIAL_KIT).map(([k, v]) => <option key={k} value={k}>{v.name}</option>)}
        </select>
      </div>

      <div className="grid lg:grid-cols-[minmax(0,1fr)_minmax(0,2fr)] gap-6">
        <ImageCard id="profile" icon={UserCircle2} title="Foto de perfil" image={SOCIAL_PROFILE} note={kit.profileNote} />
        <ImageCard id="banner" icon={ImageIcon} title="Banner" image={kit.banner} note={kit.banner ? kit.banner.note : kit.bannerNote} wide />
      </div>

      <div className={card} data-testid="social-fields">
        <h3 className="font-heading font-bold text-[#0F172A]">Datos del perfil en {kit.name}</h3>
        <div className="mt-2 divide-y divide-slate-200">
          {kit.fields.map((f) => <CopyBlock key={`${key}-${f.key}`} id={f.key} title={f.label} text={f.text} limit={f.limit} />)}
        </div>
      </div>

      <div className={card} data-testid="social-tags">
        <h3 className="font-heading font-bold text-[#0F172A] flex items-center gap-2"><Hash size={17} className="text-[#0284C7]" /> Hashtags y palabras clave</h3>
        <div className="mt-2 divide-y divide-slate-200">
          {kit.hashtags && <CopyBlock id="hashtags" title="Hashtags" text={kit.hashtags} />}
          <CopyBlock id="keywords" title="Palabras clave" text={kit.keywords} />
        </div>
      </div>

      <div className={card} data-testid="social-posts">
        <h3 className="font-heading font-bold text-[#0F172A] flex items-center gap-2"><Megaphone size={17} className="text-[#0284C7]" /> Primeras publicaciones</h3>
        <div className="mt-2 divide-y divide-slate-200">
          {kit.posts.map((p, i) => <CopyBlock key={`${key}-${i}`} id={`post-${i}`} title={p.title} text={p.text} />)}
        </div>
      </div>
    </div>
  );
};
