import { notFound } from "next/navigation";
import AuthForm from "./form";

export default async function Auth({params}: {params: Promise<{auth: string}>}) {
  const {auth} = await params;
  if (auth !== "register" && auth !== "login") notFound();
  return <AuthForm register={auth === "register"}/>;
}
