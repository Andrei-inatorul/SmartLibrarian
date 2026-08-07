import {ActiveConversation, ConversationList, NewConversation} from "../components/Conversations.jsx";
import {useState} from "react";
import {BurgerMenu} from "../components/BurgerMenu.jsx";
import {SideClock} from "../components/SideClock.jsx";
import {NoConversationScreen} from "../components/NoConversationScreen.jsx";

export function ConversationPage(){
    const [activeConversation, setActiveConversation] = useState(null);
    const [conversationRefreshKey, setConversationRefreshKey] = useState(0);

    function handleConversationDeleted(deletedConversationId) {
        if (activeConversation === deletedConversationId) {
            setActiveConversation(null);
        }
        setConversationRefreshKey((currentKey) => currentKey + 1);
    }

    function handleConversationCreated(newConversationID) {
        console.log(newConversationID);
        setActiveConversation(newConversationID);
        setConversationRefreshKey((currentKey) => currentKey + 1);
    }

    return (
        <>
            <div className="min-h-screen w-full flex flex-row">
                <BurgerMenu compactContent={<SideClock/>}>
                    <NewConversation onConversationCreated={handleConversationCreated} />
                    <ConversationList
                        setConversation={setActiveConversation}
                        activeConversation={activeConversation}
                        onConversationDeleted={handleConversationDeleted}
                        refreshKey={conversationRefreshKey}
                    />
                </BurgerMenu>
                {activeConversation?<ActiveConversation activeConversation={activeConversation}/>:<NoConversationScreen />}

            </div>

            {/*<ActiveConversation/>*/}
        </>
    )
}