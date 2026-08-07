import {useAuth} from "../context/AuthContext.jsx";

export function TitleCard() {
    const auth = useAuth();
    if(auth.user)
    {
        return (
            <nav className="w-full font-ndot text-white bold text-center bg-[#141414] text-xl p-2 z-100 flex flex-row justify-evenly items-center">
                <div>
                    Hi, <span className="bold">{auth.user?.username}</span>. Welcome back!
                </div>

                <div>
                    SMART LIBRARIAN - The Smart Way to Explore Your Library.
                </div>

                <button onClick={auth.logout} className="hover:text-shadow-2xs hover:text-shadow-red-100 hover:underline ">
                    Log out.
                </button>
            </nav>

        );
    } else
    {
        return (
            <nav className="fixed w-full font-ndot text-white bold text-center bg-[#141414] text-xl p-2 z-100 flex flex-row justify-evenly items-center">
                <div>
                    SMART LIBRARIAN - The Smart Way to Explore Your Library.
                </div>
            </nav>
        );
    }
}