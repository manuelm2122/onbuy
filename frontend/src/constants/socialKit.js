const SITE = "https://onbuysolutions.com";
const PROFILE = { src: "/social/perfil.jpg", file: "onbuysolutions-perfil.jpg", size: "1080 × 1080 px" };
const banner = (key, size, note) => ({ src: `/social/banner-${key}.jpg`, file: `onbuysolutions-banner-${key}.jpg`, size, note });

export const SOCIAL_KIT = {
  tiktok: {
    name: "TikTok",
    profileNote: "TikTok la recorta en círculo; el logo queda centrado.",
    banner: null,
    bannerNote: "TikTok no usa banner en el perfil.",
    fields: [
      { key: "nombre", label: "Nombre", limit: 30, text: "OnBuySolutions" },
      { key: "bio", label: "Biografía", limit: 80, text: "Auditorías con IA, asesoría legal y menús QR para negocios del Perú." },
      { key: "enlace", label: "Enlace del perfil", text: SITE },
    ],
    hashtags: "#OnBuySolutions #InteligenciaArtificial #Condominios #AsesoriaLegal #MenuQR #EmprendedoresPeru #NegociosPeru #TipsLegales #Peru",
    keywords: "auditoría de condominios, cuentas del edificio, asesoría legal Perú, menú QR restaurante, catálogo QR, inteligencia artificial para negocios",
    posts: [
      { title: "Video 1 · Presentación (15-20 s)", text: "Guion: «¿Sabes en qué se gasta la plata de tu edificio?» → muestra un estado de cuenta → «En OnBuySolutions una IA revisa cada factura y recibo y te entrega un informe claro».\n\nTexto del video: ¿Tu condominio rinde cuentas claras? Revisamos facturas, recibos y estados de cuenta con inteligencia artificial y te entregamos un informe en PDF. Enlace en el perfil. #Condominios #InteligenciaArtificial #Peru" },
      { title: "Video 2 · Tip legal (20-30 s)", text: "Guion: «3 cosas que debes guardar si tu inquilino no paga»: 1) el contrato, 2) los comprobantes de pago, 3) los mensajes donde reclamas la deuda.\n\nTexto del video: Si tu inquilino dejó de pagar, guarda estas 3 pruebas desde hoy. En nuestra asesoría legal con IA ordenas tu caso y redactas tus documentos. Enlace en el perfil. #TipsLegales #AsesoriaLegal #Peru" },
      { title: "Video 3 · Menú QR (15 s)", text: "Guion: graba a un cliente escaneando el QR de la mesa y pidiendo por WhatsApp.\n\nTexto del video: Tu carta en un QR: fotos, precios y pedidos por WhatsApp. Lo actualizas desde tu celular. Enlace en el perfil. #MenuQR #Restaurantes #EmprendedoresPeru" },
    ],
  },
  instagram: {
    name: "Instagram",
    profileNote: "Instagram la muestra en círculo a 320 × 320 px.",
    banner: null,
    bannerNote: "Instagram no usa banner en el perfil.",
    fields: [
      { key: "nombre", label: "Nombre", limit: 64, text: "OnBuySolutions | IA para tu negocio" },
      { key: "categoria", label: "Categoría", text: "Empresa de software" },
      { key: "bio", label: "Biografía", limit: 150, text: "Servicios digitales con inteligencia artificial\nAuditorías de condominios\nAsesoría legal y contable\nMenús y catálogos QR\nLima, Perú" },
      { key: "enlace", label: "Enlace", text: SITE },
    ],
    hashtags: "#OnBuySolutions #InteligenciaArtificial #AuditoriaDeCondominios #Condominios #AsesoriaLegal #MenuQR #CatalogoDigital #EmprendedoresPeruanos #NegociosPeru #LimaPeru",
    keywords: "auditoría de condominios Perú, junta de propietarios, asesoría legal en línea, contador, menú digital QR, catálogo QR, IA para negocios",
    posts: [
      { title: "Publicación 1 · Presentación", text: "Somos OnBuySolutions, una empresa peruana de servicios digitales con inteligencia artificial.\n\nQué hacemos:\n• Auditorías de condominios: revisamos las cuentas y entregamos un informe claro.\n• Asesoría legal y contable con IA: tu caso ordenado y tus documentos redactados.\n• Menús y catálogos QR para restaurantes, hoteles y tiendas.\n\nConoce más en el enlace de nuestro perfil.\n\n#OnBuySolutions #InteligenciaArtificial #NegociosPeru" },
      { title: "Publicación 2 · Auditorías", text: "¿Tu junta de propietarios rinde cuentas claras?\n\nSubimos facturas, recibos y estados de cuenta, la IA cruza cada documento y nuestro equipo te entrega un informe en PDF con los hallazgos.\n\nPide tu cotización desde el enlace del perfil.\n\n#Condominios #AuditoriaDeCondominios #LimaPeru" },
      { title: "Publicación 3 · Asesoría legal", text: "Desalojos, deudas, pensión de alimentos, problemas laborales.\n\nCon nuestra asesoría legal y contable con IA guardas tus archivos en un expediente, sigues tu caso paso a paso y obtienes tus documentos listos en PDF.\n\nEmpieza desde el enlace del perfil.\n\n#AsesoriaLegal #TipsLegales #Peru" },
    ],
  },
  facebook: {
    name: "Facebook",
    profileNote: "Facebook la muestra en círculo a 176 × 176 px.",
    banner: banner("facebook", "1640 × 624 px", "En celulares se recortan los lados; el texto queda dentro de la zona visible."),
    fields: [
      { key: "nombre", label: "Nombre de la página", limit: 75, text: "OnBuySolutions" },
      { key: "categoria", label: "Categoría", text: "Empresa de software · Servicio comercial" },
      { key: "presentacion", label: "Presentación", limit: 101, text: "Servicios digitales con IA: auditorías de condominios, asesoría legal y menús QR. Lima, Perú." },
      { key: "informacion", label: "Información (descripción larga)", limit: 255, text: "Empresa peruana de servicios digitales con inteligencia artificial. Auditamos las cuentas de condominios, ofrecemos asesoría legal y contable con IA y creamos menús y catálogos QR para restaurantes, hoteles y tiendas." },
      { key: "enlace", label: "Sitio web", text: SITE },
      { key: "boton", label: "Botón de acción", text: "Enviar mensaje de WhatsApp (o «Más información» hacia el sitio web)" },
    ],
    hashtags: "#OnBuySolutions #InteligenciaArtificial #Condominios #AsesoriaLegal #MenuQR #NegociosPeru",
    keywords: "auditoría de condominios, administración de edificios, asesoría legal, asesoría contable, menú QR, catálogo digital, Lima, Perú",
    posts: [
      { title: "Publicación 1 · Bienvenida", text: "Bienvenidos a la página de OnBuySolutions.\n\nSomos una empresa peruana que usa inteligencia artificial para resolver problemas concretos:\n• Auditorías de condominios con informe en PDF.\n• Asesoría legal y contable con tu caso ordenado en un expediente digital.\n• Menús y catálogos QR para restaurantes, hoteles y tiendas.\n\nConoce todos los servicios en https://onbuysolutions.com" },
      { title: "Publicación 2 · Auditorías", text: "Si eres propietario o parte de la junta directiva, tienes derecho a saber en qué se gasta el dinero del edificio.\n\nRevisamos estados de cuenta, facturas y recibos, cruzamos la información con IA y te entregamos un informe claro con los hallazgos.\n\nSolicita tu cotización: https://onbuysolutions.com/auditorias-condominios" },
      { title: "Publicación 3 · Asesoría legal", text: "¿Tienes un problema legal y no sabes por dónde empezar?\n\nEn nuestra asesoría legal y contable con IA subes tus documentos, recibes instrucciones paso a paso y descargas tus escritos listos en PDF.\n\nEmpieza aquí: https://onbuysolutions.com/asesoria-legal" },
    ],
  },
  x: {
    name: "X (Twitter)",
    profileNote: "X la muestra en círculo a 400 × 400 px.",
    banner: banner("x", "1500 × 500 px", "La foto de perfil tapa la esquina inferior izquierda; el texto está desplazado para no quedar oculto."),
    fields: [
      { key: "nombre", label: "Nombre", limit: 50, text: "OnBuySolutions" },
      { key: "bio", label: "Biografía", limit: 160, text: "Servicios digitales con inteligencia artificial: auditorías de condominios, asesoría legal y contable, y menús QR para negocios. Lima, Perú." },
      { key: "ubicacion", label: "Ubicación", limit: 30, text: "Lima, Perú" },
      { key: "enlace", label: "Sitio web", text: SITE },
    ],
    hashtags: "#InteligenciaArtificial #Condominios #AsesoriaLegal #MenuQR #Peru",
    keywords: "auditoría de condominios, IA, asesoría legal Perú, menú QR, pymes, transformación digital",
    posts: [
      { title: "Publicación 1 · Presentación (fijarla)", text: "Hola, somos OnBuySolutions. Usamos inteligencia artificial para tres cosas concretas:\n\n• Auditar las cuentas de condominios\n• Dar asesoría legal y contable\n• Crear menús y catálogos QR\n\nTodo desde Lima, Perú.\nhttps://onbuysolutions.com" },
      { title: "Publicación 2 · Auditorías", text: "¿En qué se gasta el dinero de tu edificio?\n\nUna IA cruza facturas, recibos y estados de cuenta, y te entregamos un informe en PDF con los hallazgos.\n\nhttps://onbuysolutions.com/auditorias-condominios #Condominios" },
      { title: "Publicación 3 · Asesoría legal", text: "Un caso legal ordenado se resuelve mejor: archivos guardados, plazos con recordatorios y documentos listos en PDF.\n\nAsesoría legal y contable con IA:\nhttps://onbuysolutions.com/asesoria-legal #AsesoriaLegal" },
    ],
  },
  linkedin: {
    name: "LinkedIn",
    profileNote: "Para páginas de empresa LinkedIn la muestra cuadrada a 400 × 400 px.",
    banner: banner("linkedin", "1128 × 191 px", "Medida de portada para páginas de empresa. El logo tapa la esquina inferior izquierda."),
    fields: [
      { key: "nombre", label: "Nombre de la página", limit: 100, text: "OnBuySolutions" },
      { key: "lema", label: "Lema", limit: 120, text: "Servicios digitales con inteligencia artificial para condominios, personas y negocios del Perú." },
      { key: "sector", label: "Sector", text: "Servicios y consultoría de TI" },
      { key: "descripcion", label: "Descripción", limit: 2000, text: "OnBuySolutions es una empresa peruana de servicios digitales que aplica inteligencia artificial a problemas concretos.\n\nNuestros servicios:\n• Auditorías de condominios: revisamos estados de cuenta, facturas y recibos, cruzamos la información con IA y entregamos un informe profesional en PDF.\n• Asesoría legal y contable con IA: un expediente digital que guarda y cruza los archivos del caso, da seguimiento paso a paso y redacta documentos.\n• Gusto Peruano: menús digitales con QR y páginas premium para restaurantes.\n• Hoteles QR: room service e información del hotel en un QR por habitación.\n• Tienda Fácil QR: catálogos digitales con pedidos por WhatsApp para tiendas pequeñas.\n\nTrabajamos desde Lima para todo el Perú." },
      { key: "enlace", label: "Sitio web", text: SITE },
    ],
    hashtags: "#InteligenciaArtificial #TransformacionDigital #Condominios #LegalTech #Pymes #Peru",
    keywords: "inteligencia artificial, auditoría de condominios, legaltech, asesoría contable, menú digital QR, transformación digital, pymes, Perú",
    posts: [
      { title: "Publicación 1 · Presentación", text: "Presentamos la página de OnBuySolutions en LinkedIn.\n\nSomos una empresa peruana de servicios digitales. Aplicamos inteligencia artificial donde ahorra tiempo y da claridad: la revisión de cuentas de condominios, la asesoría legal y contable, y la digitalización de restaurantes, hoteles y tiendas con QR.\n\nAquí compartiremos casos de uso, aprendizajes y novedades.\n\nhttps://onbuysolutions.com\n\n#InteligenciaArtificial #TransformacionDigital #Peru" },
      { title: "Publicación 2 · Auditorías", text: "Revisar un año de cuentas de un condominio implica cruzar cientos de facturas, recibos y movimientos bancarios.\n\nEn nuestras auditorías la IA hace ese cruce documento por documento y nuestro equipo entrega un informe con los hallazgos, para que la junta de propietarios decida con información clara.\n\nhttps://onbuysolutions.com/auditorias-condominios\n\n#Condominios #Auditoria" },
      { title: "Publicación 3 · Asesoría legal", text: "Muchas personas llegan a un problema legal con los documentos dispersos y sin saber el siguiente paso.\n\nNuestra asesoría legal y contable con IA reúne todo en un expediente digital: archivos, hechos, pagos, plazos con recordatorios y documentos listos en PDF.\n\nhttps://onbuysolutions.com/asesoria-legal\n\n#LegalTech #AsesoriaLegal" },
    ],
  },
  youtube: {
    name: "YouTube",
    profileNote: "YouTube la muestra en círculo; mínimo 98 × 98 px, recomendado 800 × 800 px.",
    banner: banner("youtube", "2560 × 1440 px", "El texto está dentro de la zona segura central (1546 × 423 px), visible en celular, computadora y TV."),
    fields: [
      { key: "nombre", label: "Nombre del canal", limit: 50, text: "OnBuySolutions" },
      { key: "descripcion", label: "Descripción del canal", limit: 1000, text: "Canal oficial de OnBuySolutions, empresa peruana de servicios digitales con inteligencia artificial.\n\nAquí encontrarás:\n• Cómo funciona una auditoría de condominios con IA.\n• Consejos legales y contables para casos frecuentes en el Perú: desalojos, deudas, pensión de alimentos y temas laborales.\n• Ideas para digitalizar tu restaurante, hotel o tienda con menús y catálogos QR.\n\nSitio web: https://onbuysolutions.com" },
      { key: "enlace", label: "Enlace del canal", text: SITE },
    ],
    hashtags: "#OnBuySolutions #InteligenciaArtificial #Condominios #AsesoriaLegal #MenuQR #Peru",
    keywords: "auditoría de condominios, junta de propietarios, asesoría legal Perú, desalojo, pensión de alimentos, menú QR, catálogo digital, inteligencia artificial",
    posts: [
      { title: "Video 1 · Tráiler del canal (60 s)", text: "Título: Qué es OnBuySolutions: servicios digitales con IA en el Perú\n\nDescripción: Conoce en un minuto qué hacemos: auditorías de condominios con inteligencia artificial, asesoría legal y contable, y menús y catálogos QR para negocios. Más información en https://onbuysolutions.com" },
      { title: "Video 2 · Auditorías (3-5 min)", text: "Título: Cómo auditar las cuentas de tu condominio paso a paso\n\nDescripción: Qué documentos pedir a la administración, qué revisar en los estados de cuenta y cómo una IA ayuda a cruzar facturas y recibos. Solicita tu cotización en https://onbuysolutions.com/auditorias-condominios" },
      { title: "Video 3 · Asesoría legal (3-5 min)", text: "Título: Tu caso legal ordenado: así funciona la asesoría legal con IA\n\nDescripción: Recorrido por el expediente digital: archivos, hechos, plazos con recordatorios y documentos listos en PDF. Empieza en https://onbuysolutions.com/asesoria-legal" },
    ],
  },
  whatsapp: {
    name: "WhatsApp Business",
    profileNote: "WhatsApp la muestra en círculo; mínimo 640 × 640 px.",
    banner: null,
    bannerNote: "El perfil de WhatsApp Business no usa banner.",
    fields: [
      { key: "nombre", label: "Nombre de la empresa", limit: 25, text: "OnBuySolutions" },
      { key: "categoria", label: "Categoría", text: "Servicio profesional" },
      { key: "info", label: "Info", limit: 139, text: "Servicios digitales con IA: auditorías de condominios, asesoría legal y menús QR." },
      { key: "descripcion", label: "Descripción", limit: 512, text: "Empresa peruana de servicios digitales con inteligencia artificial.\n\n• Auditorías de condominios con informe en PDF.\n• Asesoría legal y contable con IA.\n• Menús y catálogos QR para restaurantes, hoteles y tiendas.\n\nEscríbenos y cuéntanos qué necesitas." },
      { key: "enlace", label: "Sitio web", text: SITE },
      { key: "bienvenida", label: "Mensaje de bienvenida", text: "Hola, gracias por escribir a OnBuySolutions. Cuéntanos qué servicio te interesa (auditoría de condominios, asesoría legal o menús QR) y te atendemos enseguida." },
      { key: "ausencia", label: "Mensaje de ausencia", text: "Gracias por tu mensaje. En este momento no estamos disponibles; te responderemos en cuanto volvamos. También puedes ver nuestros servicios en https://onbuysolutions.com" },
    ],
    hashtags: "",
    keywords: "Respuestas rápidas sugeridas: /cotizacion, /asesoria, /menuqr, /horario",
    posts: [
      { title: "Estado 1 · Presentación", text: "Somos OnBuySolutions: auditorías de condominios, asesoría legal y contable con IA, y menús QR. Escríbenos para más información." },
      { title: "Estado 2 · Auditorías", text: "¿Dudas sobre las cuentas de tu edificio? Revisamos facturas, recibos y estados de cuenta y te entregamos un informe claro. Pide tu cotización por aquí." },
      { title: "Estado 3 · Asesoría legal", text: "Asesoría legal y contable con IA: tu caso ordenado, paso a paso, con documentos listos en PDF. https://onbuysolutions.com/asesoria-legal" },
    ],
  },
};

export const SOCIAL_PROFILE = PROFILE;
