import { Button } from '../components/ui'
import { useDocumentTitle } from '../lib/hooks'

export default function NotFoundPage() {
  useDocumentTitle('Sahifa topilmadi')
  return (
    <div className="flex min-h-[60vh] flex-col items-center justify-center px-4 text-center">
      <p className="font-mono text-sm text-accent">404</p>
      <h1 className="mt-2 text-3xl font-semibold tracking-tight text-fg">Sahifa topilmadi</h1>
      <p className="mt-2 max-w-md text-muted">Siz qidirayotgan sahifa mavjud emas yoki ko'chirilgan.</p>
      <div className="mt-6 flex gap-3">
        <Button to="/">Bosh sahifa</Button>
        <Button variant="secondary" to="/problems">Masalalar</Button>
      </div>
    </div>
  )
}
