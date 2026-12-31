// O contato da Horélia, lido das variáveis de ambiente da hospedagem:
//   CONTATO_WHATSAPP  só números, com 55 e DDD (exemplo: 5543900000000)
//   CONTATO_EMAIL     o e-mail de atendimento
// Fica fora do código para poder trocar sem mexer nele e sem deixar rastro no histórico. Depois de trocar, publique de novo.
module.exports = (req, res) => {
  const whatsapp = (process.env.CONTATO_WHATSAPP || '').replace(/\D/g, '');
  const email = (process.env.CONTATO_EMAIL || '').trim();
  res.setHeader('Cache-Control', 'public, max-age=0, s-maxage=300, stale-while-revalidate=600');
  res.setHeader('X-Robots-Tag', 'noindex');
  res.status(200).json({ whatsapp, email });
};
