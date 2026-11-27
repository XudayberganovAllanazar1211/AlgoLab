import { useEffect } from 'react'
import { useLocation } from 'react-router-dom'
import { VerdictBadge } from '../components/common'
import { Container } from '../components/layout'
import { Card, PageHeader } from '../components/ui'
import { useDocumentTitle } from '../lib/hooks'
import { VERDICTS } from '../lib/verdicts'

const VERDICT_HELP = {
  AC: 'Dastur barcha testlarda to\'g\'ri javob berdi.',
  WA: 'Kamida bitta testda chiqish kutilgan javobdan farq qildi. Qaysi testda xato bo\'lgani ko\'rsatiladi, ammo yashirin test ma\'lumotlari ochilmaydi.',
  TLE: 'Dastur vaqt limitidan uzoq ishladi (cheksiz sikl yoki sekin algoritm).',
  MLE: 'Dastur ruxsat etilgan xotiradan ko\'p foydalandi.',
  RE: 'Dastur xato bilan tugadi: istisno, nolga bo\'lish, massiv chegarasidan chiqish yoki noldan farqli chiqish kodi.',
  CE: 'Kod kompilyatsiya qilinmadi (Python uchun — sintaksis xatosi). Kompilyator xabari ko\'rsatiladi. Jarima hisoblanmaydi.',
  PENDING: 'Yechim tekshiruv navbatida.',
  RUNNING: 'Yechim hozir izolyatsiyalangan konteynerda tekshirilmoqda.',
  SE: 'Tekshiruv tizimida ichki xato yuz berdi. Bu sizning aybingiz emas; administratorlar qayta tekshirishi mumkin.',
}

export default function HelpPage() {
  useDocumentTitle("Qo'llanma")
  const { hash } = useLocation()
  useEffect(() => { if (hash) document.getElementById(hash.slice(1))?.scrollIntoView() }, [hash])
  const h2 = 'mb-3 text-lg font-semibold text-fg'
  return (
    <Container className="max-w-3xl space-y-6">
      <PageHeader title="Qo'llanma va qoidalar" subtitle="AlgoLab qanday ishlaydi: tekshiruv, musobaqalar va reyting." />
      <Card className="space-y-3 text-sm leading-relaxed text-muted">
        <h2 className={h2}>Yechim qanday tekshiriladi</h2>
        <p>Dasturingiz standart kirish (stdin) dan o'qishi va natijani standart chiqish (stdout) ga yozishi kerak. Har bir yechim alohida, tarmoqqa ulanmagan, faqat o'qish uchun ochilgan Docker konteynerida, imtiyozsiz foydalanuvchi nomidan va qat'iy vaqt, xotira hamda jarayonlar soni cheklovlari ostida bajariladi.</p>
        <p>Testlar ketma-ket ishga tushiriladi; birinchi muvaffaqiyatsiz testda tekshiruv to'xtaydi. Chiqish odatda bo'sh joylar e'tiborsiz qoldirilgan holda tokenlar bo'yicha solishtiriladi.</p>
        <p><b className="text-fg">Tillar:</b> Python 3.12 (<code>python3 main.py</code>) va C++17 (<code>g++ -std=gnu++17 -O2</code>).</p>
      </Card>
      <Card id="verdicts">
        <h2 className={h2}>Natijalar</h2>
        <dl className="space-y-3 text-sm">
          {Object.keys(VERDICT_HELP).map((v) => (
            <div key={v} className="grid gap-2 sm:grid-cols-[180px_1fr]">
              <dt><VerdictBadge verdict={v} /><span className="sr-only">{VERDICTS[v].label}</span></dt>
              <dd className="text-muted">{VERDICT_HELP[v]}</dd>
            </div>
          ))}
        </dl>
      </Card>
      <Card className="space-y-3 text-sm leading-relaxed text-muted">
        <h2 className={h2}>Musobaqalarda ball hisoblash</h2>
        <p>Har bir masalaning boshlang'ich qiymati bor (masalan, 500). Masala <i>t</i> daqiqada qabul qilinsa va undan oldin <i>k</i> ta noto'g'ri urinish bo'lsa, olinadigan ball:</p>
        <p className="rounded-lg bg-surface-2 px-4 py-3 font-mono text-fg">max(0.3 · x, x − ⌊x · t / 250⌋ − 50 · k)</p>
        <p>WA, TLE, MLE va RE noto'g'ri urinish hisoblanadi; kompilyatsiya xatosi hisoblanmaydi. Teng ballda kam jarima (qabul qilingan daqiqalar yig'indisi) ustun. Hisob-kitob to'liq serverda bajariladi.</p>
        <p>Tugagan musobaqalarda <b className="text-fg">virtual ishtirok</b> etish mumkin: siz uchun shaxsiy taymer ishga tushadi va natijangiz jadvalda alohida belgilanadi.</p>
      </Card>
      <Card id="rating" className="space-y-3 text-sm leading-relaxed text-muted">
        <h2 className={h2}>Reyting tizimi</h2>
        <p>Boshlang'ich reyting 1400. Har bir reytingli musobaqadan so'ng Elo asosidagi formula qo'llanadi: avval har bir ishtirokchining kutilgan o'rni boshqalar bilan g'alaba ehtimollari orqali hisoblanadi, so'ng kutilgan va haqiqiy o'rinning geometrik o'rtachasiga mos reyting topiladi va o'zgarish shu farqning yarmiga teng bo'ladi. Umumiy reyting inflyatsiyasini oldini olish uchun tuzatish qo'llanadi.</p>
        <p>Faqat kamida bitta yechim yuborgan rasmiy ishtirokchilar reytingga kiritiladi. Virtual ishtirok reytingga ta'sir qilmaydi.</p>
      </Card>
      <Card className="space-y-3 text-sm leading-relaxed text-muted">
        <h2 className={h2}>Maxfiylik</h2>
        <p>Davom etayotgan musobaqadagi yuborishlar musobaqa tugaguncha boshqalarga ko'rinmaydi. Boshqa foydalanuvchining manba kodini faqat shu masalani o'zi yechgan foydalanuvchilar ko'ra oladi. Sozlamalarda yuborishlaringizni yashirishingiz mumkin.</p>
      </Card>
    </Container>
  )
}
