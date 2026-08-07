import {LoginPage} from './pages/LoginPage'
import {useAuth} from "./context/AuthContext.jsx";
import {ConversationPage} from "./pages/ConversationPage.jsx";

function App() {
    const auth = useAuth()
    const user = auth.user;
    if(!user){
        return (
            <>
                <LoginPage />
            </>
        );
    } else
    {
        return(
            <>
                <ConversationPage></ConversationPage>

            </>
        );
    }

}

export default App
