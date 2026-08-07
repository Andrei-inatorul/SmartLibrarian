import {useEffect, useRef, useState} from "react";
import {ChatBubble} from "./ChatBubble.jsx";
import {ChatInput} from "./ChatInput.jsx";
import {TitleCard} from "./TitleCard.jsx";

const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8080";

export function NewConversation({ onConversationCreated }) {
    const [isCreating, setIsCreating] = useState(false);
    const [title, setTitle] = useState("");

    async function handleCreateConversation(event) {
        event.preventDefault();

        if (isCreating) {
            return;
        }

        const trimmedTitle = title.trim();
        if (!trimmedTitle) {
            return;
        }

        setIsCreating(true);

        try {
            const createdConversation = await createConversation(trimmedTitle);
            if (onConversationCreated) {
                onConversationCreated(createdConversation.conversation_id);
            }
            setTitle("");
        } catch (error) {
            console.error(error);
        } finally {
            setIsCreating(false);
        }
    }

    return(
        <>
            <form className="w-full flex flex-row gap-2 px-2 py-3" onSubmit={handleCreateConversation}>
                <input
                    type="text"
                    value={title}
                    onChange={(event) => setTitle(event.target.value)}
                    placeholder="Conversation title"
                    disabled={isCreating}
                    className="w-[80%] text-xs border grow-10 border-white/40 bg-transparent px-3 py-2 text-white"
                />
                <button
                    type="submit"
                    className={"border w-[20%] border-white px-3 py-2 disabled:opacity-50"}
                    disabled={isCreating || !title.trim()}
                >
                    {isCreating ? "..." : "New"}
                </button>
            </form>
        <hr className="text-white bg-white" />
    </>
    );
}

async function getConversations(signal) {
    const token = localStorage.getItem("token");

    const response = await fetch(`${API_URL}/conversations`, {
        headers: {
            Authorization: `Bearer ${token}`,
        },
        signal,
    });

    if (!response.ok) {
        throw new Error(`Request failed: ${response.status}`);
    }

    return response.json();
}

async function createConversation(title) {
    const token = localStorage.getItem("token");
    const response = await fetch(`${API_URL}/conversations`, {
        method: "POST",
        headers: {
            Authorization: `Bearer ${token}`,
            "Content-Type": "application/json",
        },
        body: JSON.stringify({ title }),
    });

    const data = await response.json();

    if (!response.ok) {
        throw new Error(data.detail || `Request failed: ${response.status}`);
    }

    return data;
}

async function deleteConversation(conversationId) {
    const token = localStorage.getItem("token");
    const response = await fetch(`${API_URL}/conversations/${conversationId}`, {
        method: "DELETE",
        headers: {
            Authorization: `Bearer ${token}`,
        },
    });

    if (!response.ok) {
        let errorDetail = `Request failed: ${response.status}`;

        try {
            const data = await response.json();
            errorDetail = data.detail || errorDetail;
        } catch { /* empty */ }

        throw new Error(errorDetail);
    }
}

export function ConversationList({
    setConversation,
    activeConversation,
    onConversationDeleted,
    refreshKey = 0,
}) {
    const [conversations, setConversations] = useState([]);
    const [deletingConversationId, setDeletingConversationId] = useState(null);

    useEffect(() => {
        const controller = new AbortController();

        async function loadConversations() {
            try {
                const data = await getConversations(controller.signal);
                setConversations(data);
            } catch (error) {
                if (error.name !== "AbortError") {
                    console.error(error);
                }
            }
        }

        loadConversations();

        return () => {
            controller.abort();
        };
    }, [refreshKey]);

    async function handleDeleteConversation(event, conversationId) {
        event.stopPropagation();

        if (deletingConversationId) {
            return;
        }

        setDeletingConversationId(conversationId);

        try {
            await deleteConversation(conversationId);
            setConversations((currentConversations) =>
                currentConversations.filter((conversation) =>
                    conversation.conversation_id !== conversationId,
                ),
            );

            if (onConversationDeleted) {
                onConversationDeleted(conversationId);
            }
        } catch (error) {
            console.error(error);
        } finally {
            setDeletingConversationId(null);
        }
    }

    return (
        <div className="flex h-full w-full flex-col bg-[#141414] pt-10 font-lettera text-white text-left">
            {conversations.map((conversation) => (
                <div
                    key={conversation.conversation_id}
                    className={`conversation-button flex w-full items-center justify-between p-5 
                        ${activeConversation === conversation.conversation_id ? "bg-white/10" : ""}`
                    }
                >
                    <button
                        type="button"
                        onClick={() =>
                            setConversation(conversation.conversation_id)
                        }
                        className="w-full text-left"
                    >
                        <h3>{conversation.title}</h3>
                        <p>{conversation.message_count} messages</p>
                    </button>
                    <button
                        type="button"
                        className="ml-3 border border-white/40 px-2 py-1 text-xs disabled:opacity-50"
                        disabled={deletingConversationId === conversation.conversation_id}
                        onClick={(event) =>
                            handleDeleteConversation(event, conversation.conversation_id)
                        }
                    >
                        {deletingConversationId === conversation.conversation_id ? "..." : "Delete"}
                    </button>
                </div>
            ))}
        </div>
    );
}

async function getMessages(conversationId, signal) {
    const token = localStorage.getItem("token");
    const response = await fetch(`${API_URL}/conversations/${conversationId}`, {
        headers: {
            Authorization: `Bearer ${token}`,
        },
        signal,
    })
    return response.json();
}

async function sendAudio(b64_audio){
    const token = localStorage.getItem("token");
    const response = await fetch(`${API_URL}/transcribe`, {
        method: "POST",
        headers: {
            Authorization: `Bearer ${token}`,
            "Content-Type": "application/json",
        },
        body: JSON.stringify({
            audio: b64_audio,
        }),
    });

    const rawText = await response.text();
    let data = null;

    try {
        data = rawText ? JSON.parse(rawText) : null;
    } catch {
        data = rawText;
    }

    if (!response.ok) {
        const errorDetail =
            typeof data === "string"
                ? data
                : data?.detail || data?.message || `Request failed: ${response.status}`;

        throw new Error(errorDetail);
    }

    if (typeof data === "string") {
        return data;
    }

    return data?.text ?? "";
}

async function createMessage(conversationId, messageText) {
     const token = localStorage.getItem("token");
     const response = await fetch(`${API_URL}/conversations/${conversationId}/messages`, {
         method: "POST",
         headers: {
             Authorization: `Bearer ${token}`,
             "Content-Type": "application/json",
         },
         body: JSON.stringify({
             message_text: messageText,
             sent_by: "user",
         }),
     });

     const data = await response.json();

     if (!response.ok) {
         throw new Error(data.detail || `Request failed: ${response.status}`);
     }

     return data;
 }

 async function getAnswer(conversationId) {
     const token = localStorage.getItem("token");
     const response = await fetch(`${API_URL}/conversations/${conversationId}/answer`, {
         method: "POST",
         headers: {
             Authorization: `Bearer ${token}`,
             "Content-Type": "application/json",
         },
     });

     const data = await response.json();

     if (!response.ok) {
         throw new Error(data.detail || `Request failed: ${response.status}`);
     }

     return data;
 }


export function ActiveConversation({activeConversation}) {
    const [messages, setMessages] = useState({ messages: [] });
    const [waitingConversationId, setWaitingConversationId] = useState(null);
    const convoID = activeConversation;
    const messagesContainerRef = useRef(null);

    useEffect(() => {
        if (!convoID) {
            return;
        }

        const controller = new AbortController();

        async function loadMessages() {
            try {
                const data = await getMessages(convoID, controller.signal);
                setMessages(data);
            } catch (error) {
                if (error.name !== "AbortError") {
                    console.error(error);
                }
            }
        }

        loadMessages();

        return () => {
            controller.abort();
        };
    }, [convoID]);

    useEffect(() => {
        if (!messagesContainerRef.current) {
            return;
        }

        messagesContainerRef.current.scrollTop = messagesContainerRef.current.scrollHeight;
    }, [convoID, messages]);

     async function handleSendMessage(messageText) {
         if (!convoID) {
             return;
         }

         try {
             const createdMessage = await createMessage(convoID, messageText);

             setMessages((currentMessages) => ({
                 ...currentMessages,
                 messages: [...(currentMessages?.messages || []), createdMessage],
             }));

             setWaitingConversationId(convoID);
             const answer = await getAnswer(convoID);

             setMessages((currentMessages) => ({
                 ...currentMessages,
                 messages: [...(currentMessages?.messages || []), answer],
             }));
         } catch (error) {
             console.error("Error sending message or getting answer:", error);
             throw error;
         } finally {
             setWaitingConversationId(null);
         }
     }

    return (

        <div className="w-full p-5 flex min-h-screen max-h-screen flex-col overflow-hidden">
            <TitleCard className={"p-0 m-0"}/>
            <div ref={messagesContainerRef} className="flex min-h-0 flex-1 flex-col overflow-y-auto p-5">
                {convoID && messages?.messages?.map((msg) => (
                    <ChatBubble
                        key={msg.message_id}
                        text={msg.message_text}
                        sender={msg.sent_by || "assistant"}
                        timestamp={msg.sent_at}
                    />
                ))}
                {convoID && waitingConversationId === convoID && (
                    <ChatBubble
                        text=""
                        sender="assistant"
                        isLoading={true}
                    />
                )}
            </div>
            <ChatInput onSend={handleSendMessage} disabled={!convoID} onAudioRecorded={sendAudio} />
        </div>
    )
}
