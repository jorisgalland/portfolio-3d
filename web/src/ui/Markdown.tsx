import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import rehypeRaw from 'rehype-raw'

// Rendu markdown des fiches projet, chargé à part (React.lazy) :
// ces bibliothèques ne servent qu'à l'ouverture d'un projet, pas au premier affichage.
export default function Markdown({ children }: { children: string }) {
  return (
    <ReactMarkdown remarkPlugins={[remarkGfm]} rehypePlugins={[rehypeRaw]}>
      {children}
    </ReactMarkdown>
  )
}
