import { LoginCard } from '../components/LoginCard';
import {TitleCard} from "../components/TitleCard.jsx";

export function LoginPage() {
    return (
        <>
        <TitleCard />
        <div
            className="w-full h-full flex flex-col items-center justify-center min-h-screen bg-cover"
            style={{ backgroundImage: `url('/wave-bg.svg')` }}
        >
            <LoginCard />
        </div>
        </>
    );
}