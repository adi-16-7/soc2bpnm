import { createRoot } from 'react-dom/client'

import App from './App'
import './styles.css'
import 'bpmn-js/dist/assets/diagram-js.css'
import 'bpmn-js/dist/assets/bpmn-js.css'
import 'bpmn-js/dist/assets/bpmn-font/css/bpmn.css'
import 'bpmn-js/dist/assets/bpmn-font/css/bpmn-embedded.css'

const root = createRoot(document.getElementById('root')!)
root.render(<App />)
